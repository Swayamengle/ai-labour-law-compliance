"""
legal_discovery_service.py

Automated Discovery, Ingestion, and Legal Lifecycle Management for official
Indian Labour & Employment Law Documents.

Features:
- Database-backed discovery using enabled LegalRepository records
- Strict content validation (rejects HTML error pages and invalid PDF payloads)
- Separation of official website URLs from internal stored document references
- Content hash verification (SHA-256) to detect duplicates and changed versions
- Version preservation (archives previous versions when an enactment/notification updates)
- Pure text extraction via PyMuPDF / PaddleOCR (NO Gemini calls)
- Legal review status enforcement: all newly discovered or modified documents
  default to PENDING_REVIEW and are NOT activated until approved by an administrator.
"""

import hashlib
import logging
import re
import urllib.parse
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.legal_repository import LegalRepository
from app.models.legal_source import LegalKnowledgeSource
from app.services.legal_sources_config import APPROVED_OFFICIAL_SOURCES
from app.services.pdf_extractor import extract_text_from_pdf

logger = logging.getLogger(__name__)

AUTOMATED_LEGAL_SOURCE_DIR = Path("indian_labour_law_sources/automated")
AUTOMATED_LEGAL_EXTRACTED_DIR = Path("extracted/labour_laws")
BUNDLED_LEGAL_SOURCE_DIR = Path("indian_labour_law_sources")

USER_AGENT = "LexJuris-LegalComplianceBot/1.0 (+https://lexjuris.gov.in/bot; automated legal source discovery)"

# Custom fetch hook for testing / mocking
_custom_downloader: Optional[Callable[[str], bytes]] = None


def set_custom_downloader(downloader: Optional[Callable[[str], bytes]]) -> None:
    """Set custom downloader function for testing/mocking network requests."""
    global _custom_downloader
    _custom_downloader = downloader


def default_download_bytes(url: str, timeout: int = 15) -> bytes:
    """Download bytes from URL using safe network client with browser user agent, certifi CA, and NIC fallback."""
    if _custom_downloader is not None:
        return _custom_downloader(url)

    # Check if a matching bundled file exists locally (offline fallback)
    local_match = find_local_bundled_pdf_for_url(url)
    if local_match and local_match.exists():
        with open(local_match, "rb") as f:
            return f.read()

    from app.services.legal_recovery_service import safe_fetch_bytes
    success, data, err, status = safe_fetch_bytes(url, timeout=timeout)
    if not success or data is None:
        if status is not None:
            raise urllib.error.HTTPError(url, status, err or f"HTTP {status}", {}, None)
        raise urllib.error.URLError(err or "Failed to download legal document.")
    return data


def find_local_bundled_pdf_for_url(url: str) -> Optional[Path]:
    """Search BUNDLED_LEGAL_SOURCE_DIR for an existing PDF matching URL filename."""
    url_filename = url.split("/")[-1].split("?")[0]
    if not url_filename.lower().endswith(".pdf"):
        return None

    # Exact match in bundled dir
    exact = BUNDLED_LEGAL_SOURCE_DIR / url_filename
    if exact.exists():
        return exact

    # Stem match
    stem = Path(url_filename).stem.lower().replace("_", " ").replace("-", " ")
    for pdf in BUNDLED_LEGAL_SOURCE_DIR.glob("*.pdf"):
        pdf_stem = pdf.stem.lower().replace("_", " ").replace("-", " ")
        if stem in pdf_stem or pdf_stem in stem:
            return pdf

    return None


def compute_sha256(data: bytes) -> str:
    """Compute hex SHA-256 digest of binary content."""
    return hashlib.sha256(data).hexdigest()


def is_valid_pdf_payload(content: bytes) -> Tuple[bool, str]:
    """
    Validate that downloaded bytes form a genuine PDF document.
    Rejects HTML error pages and malformed/empty files.
    """
    if not content or len(content) < 32:
        return False, "Downloaded file is empty or too small to be a PDF."

    # Check for HTML content disguised as PDF
    sample = content[:500].lower()
    if b'<!doctype html' in sample or b'<html' in sample or b'<body' in sample:
        return False, "Downloaded content is an HTML error page, not a valid legal PDF."

    # Valid PDFs must begin with %PDF- header (allowing minor leading whitespace)
    stripped = content.lstrip()
    if not stripped.startswith(b'%PDF-'):
        return False, "Downloaded content does not start with valid '%PDF-' header."

    # Must contain EOF trailer marker
    if b'%%EOF' not in content[-2048:]:
        # Allow if fits in small valid test PDF
        if b'%%EOF' not in content:
            return False, "Downloaded PDF is truncated or missing '%%EOF' end-of-file marker."

    return True, "Valid PDF"


def classify_document_type(title: str, text: Optional[str] = None) -> str:
    """
    Classify legal document type from title and text.
    Distinguishes Drafts, Amendments, Notifications, Rules, Gazette, Consolidated Legislation, and Acts.
    """
    clean_title = title.lower()

    if any(k in clean_title for k in ["draft", "proposed", "preliminary"]):
        return "Draft"
    if any(k in clean_title for k in ["amendment", "amending", "amended"]):
        return "Amendment"
    if any(k in clean_title for k in ["notification", "s.o.", "g.s.r.", "order no", "circular", "directive"]):
        return "Notification"
    if "gazette" in clean_title:
        return "Gazette"
    if any(k in clean_title for k in ["rules", "regulations", "rule"]):
        return "Rules"
    if any(k in clean_title for k in ["consolidated", "bare act"]):
        return "Consolidated Legislation"
    if any(k in clean_title for k in ["act", "code"]):
        return "Act"

    return "Notification"


def sanitize_filename(filename: str) -> str:
    """Sanitize string for safe filesystem usage."""
    cleaned = re.sub(r'[\\/*?:"<>|]', "", filename)
    return cleaned.replace(" ", "_")[:120]


def sync_bundled_registry_into_db(db: Session) -> int:
    """
    Synchronize legacy labour_law_registry.json bundled sources into the database
    if they do not already exist, marking them as APPROVED, BUNDLED, and active.
    Does NOT store internal bundled:// paths in source_url.
    """
    import json
    registry_path = Path("labour_law_registry.json")
    if not registry_path.exists():
        return 0

    try:
        with open(registry_path, "r", encoding="utf-8") as f:
            registry = json.load(f)
    except Exception as e:
        logger.warning(f"Could not load registry for sync: {e}")
        return 0

    synced_count = 0
    for filename, data in registry.items():
        doc_id = data.get("document_id")
        sha256 = data.get("sha256")
        
        # Check if already present by chroma_doc_id or document_title
        existing = db.query(LegalKnowledgeSource).filter(
            (LegalKnowledgeSource.chroma_doc_id == doc_id) |
            (LegalKnowledgeSource.document_title == filename)
        ).first()

        if existing:
            # Clean up legacy bundled:// if present in existing record
            if existing.source_url and existing.source_url.startswith("bundled://"):
                existing.source_url = None
                existing.source_type = "BUNDLED"
                existing.source_verification_status = "VERIFIED"
                existing.local_document_ref = f"doc_{existing.id}"
                db.commit()
            continue

        pdf_path = BUNDLED_LEGAL_SOURCE_DIR / filename
        extracted_txt = AUTOMATED_LEGAL_EXTRACTED_DIR / f"labourlaw_{pdf_path.stem}.txt"

        source_record = LegalKnowledgeSource(
            source_url=None,  # Do NOT store internal bundled:// in source_url
            source_name="Bundled Central Labour Enactments",
            source_type="BUNDLED",
            source_verification_status="VERIFIED",
            document_title=filename,
            jurisdiction="Central",
            document_type=classify_document_type(filename),
            publication_date=None,
            effective_date=None,
            content_hash=sha256 or (compute_sha256(open(pdf_path, "rb").read()) if pdf_path.exists() else "0"*64),
            local_document_ref=f"doc_{doc_id}",
            file_path=str(pdf_path) if pdf_path.exists() else None,
            extracted_text_path=str(extracted_txt) if extracted_txt.exists() else None,
            version=1,
            processing_status="EXTRACTED",
            legal_review_status="APPROVED",
            indexing_status="INDEXED",
            is_active=True,
            page_count=data.get("page_count", 0),
            chunk_count=data.get("chunk_count", 0),
            chroma_doc_id=doc_id,
        )
        db.add(source_record)
        synced_count += 1

    if synced_count > 0:
        db.commit()
        logger.info(f"Synchronized {synced_count} bundled labour laws into legal_sources database table.")

    return synced_count


def process_seed_document(
    seed: Dict[str, Any],
    source_info: Dict[str, Any],
    db: Session,
    download_fn: Callable[[str], bytes] = default_download_bytes,
    repository_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Process a single legal document seed:
    1. Fetch binary content and validate it is a genuine legal PDF
    2. Check duplicate / content hash
    3. Handle version changes if document content updated
    4. Extract text using existing extract_text_from_pdf (PyMuPDF / OCR)
    5. Save record with legal_review_status = PENDING_REVIEW and indexing_status = NOT_INDEXED
    """
    url = seed["url"]
    title = seed["title"]
    source_name = source_info["name"]
    jurisdiction = seed.get("jurisdiction", source_info.get("jurisdiction", "Central"))
    doc_type = seed.get("document_type") or classify_document_type(title)
    pub_date = seed.get("publication_date")
    eff_date = seed.get("effective_date")
    source_type = "DIRECT_PDF" if url.lower().endswith(".pdf") else "OFFICIAL_WEB"

    AUTOMATED_LEGAL_SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    AUTOMATED_LEGAL_EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)

    recovered = False
    recovery_notes = None
    alternative_url = None
    content_bytes = None
    now = datetime.now(timezone.utc)

    # 1. Download document content
    try:
        content_bytes = download_fn(url)
    except Exception as e:
        logger.error(f"Failed to download legal document from '{url}': {e}")
        http_status = getattr(e, "code", None)
        err_str = str(e)
        if "404" in err_str:
            fail_cat = "HTTP_404_NOT_FOUND"
        elif "403" in err_str:
            fail_cat = "HTTP_403_FORBIDDEN"
        elif "429" in err_str:
            fail_cat = "HTTP_429_TOO_MANY_REQUESTS"
        elif "50" in err_str:
            fail_cat = "HTTP_SERVER_ERROR"
        elif "CERTIFICATE_VERIFY_FAILED" in err_str or "SSL" in err_str:
            fail_cat = "SSL_CERTIFICATE_ERROR"
        elif "timed out" in err_str.lower() or "timeout" in err_str.lower():
            fail_cat = "TIMEOUT_ERROR"
        else:
            fail_cat = "NETWORK_ERROR"

        # Attempt Alternative-Source Recovery
        from app.services.legal_recovery_service import recover_from_alternative_official_source
        recovery = recover_from_alternative_official_source(
            title=title,
            jurisdiction=jurisdiction,
            document_type=doc_type,
            failed_url=url,
            db=db,
        )
        if recovery.success and recovery.content_bytes:
            content_bytes = recovery.content_bytes
            alternative_url = recovery.candidate_url
            recovery_notes = recovery.provenance_notes
            recovered = True
        else:
            existing = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.source_url == url).first()
            upload_hint = "Download failed and alternative recovery found no match. Use Manual Upload to supply this document."
            if not existing:
                failed_record = LegalKnowledgeSource(
                    source_url=url,
                    resolved_url=url,
                    source_name=source_name,
                    source_type=source_type,
                    source_verification_status="OFFICIAL_DOMAIN",
                    document_title=title,
                    jurisdiction=jurisdiction,
                    document_type=doc_type,
                    publication_date=pub_date,
                    effective_date=eff_date,
                    content_hash="FAILED",
                    repository_id=repository_id,
                    processing_status="DOWNLOAD_FAILED",
                    legal_review_status="PENDING_REVIEW",
                    indexing_status="NOT_INDEXED",
                    error_message=f"Download failed: {err_str}",
                    http_status=http_status,
                    failure_category=fail_cat,
                    download_attempts=1,
                    last_attempted_at=now,
                    upload_reason=upload_hint,
                    is_active=False,
                )
                db.add(failed_record)
                db.commit()
                return {"status": "FAILED", "title": title, "url": url, "error": err_str, "failure_category": fail_cat}
            else:
                existing.processing_status = "DOWNLOAD_FAILED"
                existing.error_message = f"Download failed: {err_str}"
                existing.http_status = http_status
                existing.failure_category = fail_cat
                existing.download_attempts = (existing.download_attempts or 0) + 1
                existing.last_attempted_at = now
                existing.upload_reason = upload_hint
                existing.indexing_status = "NOT_INDEXED"
                existing.is_active = False
                db.commit()
                return {"status": "FAILED", "title": title, "url": url, "error": err_str, "failure_category": fail_cat}

    # 2. Content validation check: ensure genuine PDF, reject HTML error pages
    is_valid_pdf, validation_reason = is_valid_pdf_payload(content_bytes)
    if not is_valid_pdf and not recovered:
        logger.warning(f"Payload from '{url}' failed PDF check: {validation_reason}. Attempting alternative recovery...")
        from app.services.legal_recovery_service import recover_from_alternative_official_source
        recovery = recover_from_alternative_official_source(
            title=title,
            jurisdiction=jurisdiction,
            document_type=doc_type,
            failed_url=url,
            db=db,
        )
        if recovery.success and recovery.content_bytes:
            content_bytes = recovery.content_bytes
            alternative_url = recovery.candidate_url
            recovery_notes = recovery.provenance_notes
            recovered = True
            is_valid_pdf = True
        else:
            err_msg = f"Invalid document: {validation_reason}"
            existing = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.source_url == url).first()
            fail_cat = "HTML_ERROR_PAGE" if "html" in validation_reason.lower() else "INVALID_PDF_PAYLOAD"
            upload_hint = "Downloaded payload is not a valid PDF. Use Manual Upload to supply this document."
            if not existing:
                failed_record = LegalKnowledgeSource(
                    source_url=url,
                    resolved_url=url,
                    source_name=source_name,
                    source_type=source_type,
                    source_verification_status="OFFICIAL_DOMAIN",
                    document_title=title,
                    jurisdiction=jurisdiction,
                    document_type=doc_type,
                    publication_date=pub_date,
                    effective_date=eff_date,
                    content_hash="INVALID",
                    repository_id=repository_id,
                    processing_status="DOWNLOAD_FAILED",
                    legal_review_status="PENDING_REVIEW",
                    indexing_status="NOT_INDEXED",
                    error_message=err_msg,
                    http_status=200,
                    failure_category=fail_cat,
                    download_attempts=1,
                    last_attempted_at=now,
                    upload_reason=upload_hint,
                    is_active=False,
                )
                db.add(failed_record)
                db.commit()
            else:
                existing.processing_status = "DOWNLOAD_FAILED"
                existing.error_message = err_msg
                existing.http_status = 200
                existing.failure_category = fail_cat
                existing.download_attempts = (existing.download_attempts or 0) + 1
                existing.last_attempted_at = now
                existing.upload_reason = upload_hint
                existing.indexing_status = "NOT_INDEXED"
                existing.is_active = False
                db.commit()
            return {"status": "FAILED", "title": title, "url": url, "error": err_msg, "failure_category": fail_cat}

    content_hash = compute_sha256(content_bytes)
    local_ref = f"doc_{sanitize_filename(title)[:50]}_{content_hash[:8]}"

    # 3. Check existing record with same source_url
    existing_record = (
        db.query(LegalKnowledgeSource)
        .filter(LegalKnowledgeSource.source_url == url)
        .order_by(desc(LegalKnowledgeSource.version))
        .first()
    )

    if existing_record:
        # Same hash and already extracted => UNCHANGED / SKIPPED
        if existing_record.content_hash == content_hash and existing_record.processing_status in ("EXTRACTED", "INDEXED"):
            logger.info(f"Unchanged document for '{url}' (hash: {content_hash[:8]}). Skipping download/extraction.")
            return {
                "status": "SKIPPED",
                "title": existing_record.document_title,
                "url": url,
                "document_id": existing_record.id,
                "legal_review_status": existing_record.legal_review_status,
                "reason": "Content unchanged",
            }

        # If previous attempt had failed or hash changed:
        if existing_record.content_hash != content_hash and existing_record.content_hash not in ("FAILED", "INVALID"):
            # Content changed => Preserves previous version, create new version!
            logger.info(f"Detected updated content for '{url}'! Incrementing version from {existing_record.version}.")
            new_version = existing_record.version + 1
            safe_name = sanitize_filename(f"{title}_v{new_version}")
            pdf_path = AUTOMATED_LEGAL_SOURCE_DIR / f"{safe_name}.pdf"
            with open(pdf_path, "wb") as f:
                f.write(content_bytes)

            extraction_status = "UNKNOWN"
            page_count = 0
            text_file_path = None
            error_msg = None

            try:
                (
                    text_file_path,
                    page_count,
                    extraction_status,
                    _,
                    _,
                    _,
                ) = extract_text_from_pdf(
                    pdf_path=pdf_path,
                    filename_prefix=f"labourlaw_{safe_name}",
                    extracted_dir=AUTOMATED_LEGAL_EXTRACTED_DIR,
                )
            except Exception as e:
                extraction_status = "FAILED"
                error_msg = f"Extraction failed: {str(e)}"

            new_record = LegalKnowledgeSource(
                source_url=url,
                resolved_url=url,
                source_name=source_name,
                source_type=source_type,
                source_verification_status="OFFICIAL_DOMAIN",
                document_title=title,
                jurisdiction=jurisdiction,
                document_type=doc_type,
                publication_date=pub_date,
                effective_date=eff_date,
                content_hash=content_hash,
                local_document_ref=local_ref,
                file_path=str(pdf_path),
                extracted_text_path=str(text_file_path) if text_file_path else None,
                repository_id=repository_id,
                version=new_version,
                previous_version_id=existing_record.id,
                processing_status="EXTRACTED" if extraction_status == "TEXT_EXTRACTED" else "EXTRACTION_FAILED",
                legal_review_status="PENDING_REVIEW",
                indexing_status="NOT_INDEXED",
                error_message=error_msg,
                page_count=page_count,
                chunk_count=0,
                is_active=False,
            )
            db.add(new_record)
            db.commit()
            db.refresh(new_record)

            return {
                "status": "UPDATED",
                "title": title,
                "url": url,
                "document_id": new_record.id,
                "version": new_version,
                "previous_version_id": existing_record.id,
                "processing_status": new_record.processing_status,
                "legal_review_status": new_record.legal_review_status,
            }
        else:
            # Retrying previously failed download of same version
            safe_name = sanitize_filename(f"{title}_v{existing_record.version}")
            pdf_path = AUTOMATED_LEGAL_SOURCE_DIR / f"{safe_name}.pdf"
            with open(pdf_path, "wb") as f:
                f.write(content_bytes)

            try:
                (
                    text_file_path,
                    page_count,
                    extraction_status,
                    _,
                    _,
                    _,
                ) = extract_text_from_pdf(
                    pdf_path=pdf_path,
                    filename_prefix=f"labourlaw_{safe_name}",
                    extracted_dir=AUTOMATED_LEGAL_EXTRACTED_DIR,
                )
            except Exception as e:
                extraction_status = "FAILED"
                error_msg = f"Extraction failed: {str(e)}"
                text_file_path = None
                page_count = 0

            existing_record.content_hash = content_hash
            existing_record.file_path = str(pdf_path)
            existing_record.extracted_text_path = str(text_file_path) if text_file_path else None
            existing_record.local_document_ref = local_ref
            existing_record.processing_status = "EXTRACTED" if extraction_status == "TEXT_EXTRACTED" else "EXTRACTION_FAILED"
            existing_record.error_message = None if extraction_status == "TEXT_EXTRACTED" else error_msg
            existing_record.page_count = page_count
            existing_record.repository_id = repository_id or existing_record.repository_id
            existing_record.http_status = 200
            existing_record.failure_category = None
            existing_record.last_attempted_at = now
            existing_record.alternative_source_url = alternative_url
            existing_record.resolved_url = alternative_url or existing_record.resolved_url or url
            existing_record.source_verification_status = "RECOVERED_ALTERNATIVE" if recovered else "OFFICIAL_DOMAIN"
            if recovered:
                existing_record.upload_reason = recovery_notes
            db.commit()
            return {
                "status": "NEW",
                "title": title,
                "url": url,
                "document_id": existing_record.id,
                "version": existing_record.version,
                "processing_status": existing_record.processing_status,
                "legal_review_status": existing_record.legal_review_status,
            }

    # 4. Fresh document (New URL)
    safe_name = sanitize_filename(f"{title}_v1")
    pdf_path = AUTOMATED_LEGAL_SOURCE_DIR / f"{safe_name}.pdf"
    with open(pdf_path, "wb") as f:
        f.write(content_bytes)

    extraction_status = "UNKNOWN"
    page_count = 0
    text_file_path = None
    error_msg = None

    try:
        (
            text_file_path,
            page_count,
            extraction_status,
            _,
            _,
            _,
        ) = extract_text_from_pdf(
            pdf_path=pdf_path,
            filename_prefix=f"labourlaw_{safe_name}",
            extracted_dir=AUTOMATED_LEGAL_EXTRACTED_DIR,
        )
    except Exception as e:
        extraction_status = "FAILED"
        error_msg = f"Extraction failed: {str(e)}"

    record = LegalKnowledgeSource(
        source_url=url,
        resolved_url=alternative_url or url,
        source_name=source_name,
        source_type=source_type,
        source_verification_status="RECOVERED_ALTERNATIVE" if recovered else "OFFICIAL_DOMAIN",
        document_title=title,
        jurisdiction=jurisdiction,
        document_type=doc_type,
        publication_date=pub_date,
        effective_date=eff_date,
        content_hash=content_hash,
        local_document_ref=local_ref,
        file_path=str(pdf_path),
        extracted_text_path=str(text_file_path) if text_file_path else None,
        repository_id=repository_id,
        version=1,
        previous_version_id=None,
        processing_status="EXTRACTED" if extraction_status == "TEXT_EXTRACTED" else "EXTRACTION_FAILED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        error_message=error_msg,
        http_status=200,
        failure_category=None,
        download_attempts=1,
        last_attempted_at=now,
        alternative_source_url=alternative_url,
        upload_reason=recovery_notes if recovered else None,
        page_count=page_count,
        chunk_count=0,
        is_active=False,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "status": "NEW",
        "title": title,
        "url": url,
        "document_id": record.id,
        "version": 1,
        "processing_status": record.processing_status,
        "legal_review_status": record.legal_review_status,
    }


def ingest_single_official_document(
    db: Session,
    url: str,
    title: str,
    source_name: str,
    jurisdiction: str,
    doc_type: Optional[str] = None,
    pub_date: Optional[str] = None,
    eff_date: Optional[str] = None,
    source_type: Optional[str] = None,
    repository_id: Optional[int] = None,
    download_fn: Callable[[str], bytes] = default_download_bytes,
) -> Dict[str, Any]:
    """
    Ingest or retry a single official legal document by URL.
    """
    seed = {
        "url": url,
        "title": title,
        "jurisdiction": jurisdiction,
        "document_type": doc_type,
        "publication_date": pub_date,
        "effective_date": eff_date,
    }
    source_info = {
        "name": source_name,
        "jurisdiction": jurisdiction,
    }
    return process_seed_document(
        seed=seed,
        source_info=source_info,
        db=db,
        download_fn=download_fn,
        repository_id=repository_id,
    )


def run_legal_discovery(
    db: Session,
    source_ids: Optional[List[str]] = None,
    download_fn: Callable[[str], bytes] = default_download_bytes,
) -> Dict[str, Any]:
    """
    Run automated discovery across database-configured enabled repositories.
    Only enabled, non-archived repositories are included.
    """
    # Ensure bundled laws are synced first
    sync_bundled_registry_into_db(db)

    # Query enabled repositories from database
    repo_query = db.query(LegalRepository).filter(
        LegalRepository.is_enabled == True,
        LegalRepository.is_archived == False
    )

    if source_ids:
        # Filter by repo_key or string ID
        repo_query = repo_query.filter(
            (LegalRepository.repo_key.in_(source_ids)) |
            (LegalRepository.id.in_([int(s) for s in source_ids if s.isdigit()]))
        )

    active_repos = repo_query.order_by(LegalRepository.id).all()
    if not active_repos:
        logger.info("No enabled official repositories found for discovery.")
        return {
            "sources_scanned": 0,
            "statistics": {"total_checked": 0, "new": 0, "updated": 0, "skipped": 0, "failed": 0},
            "results": [],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    # Map approved seeds by repo_key
    seeds_by_key = {s["id"]: s.get("seeds", []) for s in APPROVED_OFFICIAL_SOURCES}

    results: List[Dict[str, Any]] = []
    stats = {"total_checked": 0, "new": 0, "updated": 0, "skipped": 0, "failed": 0}

    for repo in active_repos:
        seeds = seeds_by_key.get(repo.repo_key, [])
        source_info = {
            "name": repo.name,
            "jurisdiction": repo.jurisdiction,
            "base_url": repo.base_url,
        }

        for seed in seeds:
            stats["total_checked"] += 1
            res = process_seed_document(
                seed=seed,
                source_info=source_info,
                db=db,
                download_fn=download_fn,
                repository_id=repo.id,
            )
            results.append(res)
            st = res.get("status", "FAILED").lower()
            if st in stats:
                stats[st] += 1
            else:
                stats["failed"] += 1

    return {
        "sources_scanned": len(active_repos),
        "statistics": stats,
        "results": results,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
