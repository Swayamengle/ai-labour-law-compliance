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

from app.core.config import (
    BACKEND_ROOT,
    EXTRACTED_TMP_DIR,
    LEGAL_CLEANED_DIR,
    LEGAL_REGISTRY_PATH,
    LEGAL_SOURCES_DIR,
    cleanup_raw_extracted_file,
    resolve_backend_path,
)
from app.models.legal_repository import LegalRepository
from app.models.legal_source import LegalKnowledgeSource
from app.services.legal_sources_config import APPROVED_OFFICIAL_SOURCES
from app.services.pdf_extractor import extract_text_from_pdf
from app.services.text_cleaner import clean_text

_ORIGINAL_EXTRACT_FN = extract_text_from_pdf

logger = logging.getLogger(__name__)

AUTOMATED_LEGAL_SOURCE_DIR = LEGAL_SOURCES_DIR
AUTOMATED_LEGAL_EXTRACTED_DIR = EXTRACTED_TMP_DIR
BUNDLED_LEGAL_SOURCE_DIR = LEGAL_SOURCES_DIR

USER_AGENT = "LexJuris-LegalComplianceBot/1.0 (+https://lexjuris.gov.in/bot; automated legal source discovery)"

# Custom fetch hook for testing / mocking
_custom_downloader: Optional[Callable[[str], bytes]] = None


def set_custom_downloader(downloader: Optional[Callable[[str], bytes]]) -> None:
    """Set custom downloader function for testing/mocking network requests."""
    global _custom_downloader
    _custom_downloader = downloader


def default_download_bytes(url: str, timeout: int = 15) -> bytes:
    """Download bytes from an approved HTTPS official URL without masking failures with local files."""
    if _custom_downloader is not None:
        return _custom_downloader(url)

    from app.services.legal_recovery_service import safe_fetch_document
    res = safe_fetch_document(url, timeout=timeout)
    if not res.success or res.content_bytes is None:
        raise DownloadFetchError(
            message=res.error_message or "Failed to download legal document.",
            http_status=res.http_status,
            failure_category=res.failure_category or "NETWORK_ERROR",
            final_url=res.final_url or url,
            content_type=res.content_type,
        )
    return res.content_bytes


class DownloadFetchError(Exception):
    """Structured download error preserving HTTP status and failure category."""

    def __init__(
        self,
        message: str,
        http_status: Optional[int] = None,
        failure_category: str = "NETWORK_ERROR",
        final_url: Optional[str] = None,
        content_type: Optional[str] = None,
    ):
        super().__init__(message)
        self.http_status = http_status
        self.failure_category = failure_category
        self.final_url = final_url
        self.content_type = content_type


def _classify_download_exception(exc: Exception) -> Tuple[Optional[int], str, str]:
    """Classify download exception using structured types/codes rather than fragile substring matching."""
    import socket
    import ssl

    if isinstance(exc, DownloadFetchError):
        return exc.http_status, exc.failure_category, str(exc)

    if isinstance(exc, urllib.error.HTTPError):
        from app.services.legal_recovery_service import classify_http_status
        return exc.code, classify_http_status(exc.code), f"HTTP Error {exc.code}: {exc.reason}"

    if isinstance(exc, (ssl.SSLCertVerificationError, ssl.SSLError)):
        return None, "SSL_CERTIFICATE_ERROR", str(exc)

    if isinstance(exc, socket.gaierror):
        return None, "DNS_RESOLUTION_ERROR", str(exc)

    if isinstance(exc, (socket.timeout, TimeoutError)):
        return None, "TIMEOUT_ERROR", str(exc)

    if isinstance(exc, ConnectionError):
        return None, "CONNECTION_ERROR", str(exc)

    if isinstance(exc, urllib.error.URLError):
        reason = exc.reason
        if isinstance(reason, (ssl.SSLCertVerificationError, ssl.SSLError)):
            return None, "SSL_CERTIFICATE_ERROR", str(reason)
        if isinstance(reason, socket.gaierror):
            return None, "DNS_RESOLUTION_ERROR", str(reason)
        if isinstance(reason, (socket.timeout, TimeoutError)):
            return None, "TIMEOUT_ERROR", str(reason)
        if isinstance(reason, ConnectionError):
            return None, "CONNECTION_ERROR", str(reason)
        reason_str = str(reason)
        if "CERTIFICATE_VERIFY_FAILED" in reason_str or "SSL" in reason_str.upper():
            return None, "SSL_CERTIFICATE_ERROR", reason_str
        if "timed out" in reason_str.lower():
            return None, "TIMEOUT_ERROR", reason_str
        return None, "NETWORK_ERROR", reason_str

    err_str = str(exc)
    if "404" in err_str and "HTTP" in err_str:
        return 404, "HTTP_404_NOT_FOUND", err_str
    if "403" in err_str and "HTTP" in err_str:
        return 403, "HTTP_403_FORBIDDEN", err_str
    if "429" in err_str and "HTTP" in err_str:
        return 429, "HTTP_429_TOO_MANY_REQUESTS", err_str
    if "CERTIFICATE_VERIFY_FAILED" in err_str:
        return None, "SSL_CERTIFICATE_ERROR", err_str
    if "timed out" in err_str.lower():
        return None, "TIMEOUT_ERROR", err_str
    return getattr(exc, "code", None), "NETWORK_ERROR", err_str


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


def _legal_cleaned_file_path(title_or_stem: str, content_hash: str) -> Path:
    slug = re.sub(r"[^a-z0-9]+", "_", title_or_stem.lower()).strip("_")[:80] or "legal_doc"
    return LEGAL_CLEANED_DIR / f"{slug}_{content_hash[:8]}.cleaned.txt"


def _to_stored_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(BACKEND_ROOT.resolve()))
    except ValueError:
        return str(path)


def extract_and_clean_legal_pdf(
    pdf_path: Path,
    title_or_stem: str,
    content_hash: str,
) -> Tuple[Optional[str], int, str, Optional[str]]:
    """
    Extract raw text into EXTRACTED_TMP_DIR, clean it into LEGAL_CLEANED_DIR,
    verify non-empty cleaned output, and auto-delete the raw temp file on success.
    Retains the raw temp file on failure for retry/debug.
    """
    import app.services.pdf_extractor as _pdf_extractor_mod
    extract_fn = (
        extract_text_from_pdf
        if extract_text_from_pdf is not _ORIGINAL_EXTRACT_FN
        else _pdf_extractor_mod.extract_text_from_pdf
    )
    (
        text_file_path,
        page_count,
        extraction_status,
        _,
        _,
        _,
    ) = extract_fn(
        pdf_path=pdf_path,
        filename_prefix=f"legal_{sanitize_filename(title_or_stem)[:60]}_{content_hash[:8]}",
        extracted_dir=AUTOMATED_LEGAL_EXTRACTED_DIR,
    )

    if extraction_status == "TEXT_EXTRACTED" and text_file_path:
        raw_path = resolve_backend_path(text_file_path)
        if raw_path.exists():
            with open(raw_path, "r", encoding="utf-8") as f:
                raw_text = f.read()

            cleaned_text = clean_text(raw_text)
            if not cleaned_text or not cleaned_text.strip():
                logger.warning("Legal cleaning yielded empty text for '%s'; keeping raw temp file.", title_or_stem)
                return str(raw_path), page_count, "FAILED", "Cleaned text is empty"

            LEGAL_CLEANED_DIR.mkdir(parents=True, exist_ok=True)
            cleaned_file = _legal_cleaned_file_path(title_or_stem, content_hash)
            with open(cleaned_file, "w", encoding="utf-8") as f:
                f.write(cleaned_text)

            if not cleaned_file.exists() or cleaned_file.stat().st_size == 0:
                logger.warning("Cleaned legal file verification failed for '%s'; keeping raw temp file.", title_or_stem)
                return str(raw_path), page_count, "FAILED", "Cleaned text file verification failed"

            cleanup_raw_extracted_file(raw_path, stage=f"legal_extract:{content_hash[:8]}")
            return _to_stored_path(cleaned_file), page_count, "TEXT_EXTRACTED", None

        return str(text_file_path), page_count, "TEXT_EXTRACTED", None

    return (str(text_file_path) if text_file_path else None), page_count, extraction_status, None


def sync_bundled_registry_into_db(db: Session) -> int:
    """
    Synchronize legacy labour_law registry bundled sources into the database
    if they do not already exist, marking them as APPROVED, BUNDLED, and active.
    Does NOT store internal bundled:// paths in source_url.
    """
    import json
    registry_path = LEGAL_REGISTRY_PATH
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
        cleaned_txt = None
        if data.get("cleaned_text_path"):
            candidate_txt = resolve_backend_path(data["cleaned_text_path"])
            if candidate_txt.exists():
                cleaned_txt = candidate_txt
        if cleaned_txt is None and sha256:
            candidate_txt = _legal_cleaned_file_path(Path(filename).stem, sha256)
            if candidate_txt.exists():
                cleaned_txt = candidate_txt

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
            file_path=_to_stored_path(pdf_path) if pdf_path.exists() else None,
            extracted_text_path=_to_stored_path(cleaned_txt) if cleaned_txt else None,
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
    verification_status = "OFFICIAL_DOMAIN"
    resolved_final_url = url
    content_bytes = None
    now = datetime.now(timezone.utc)

    # 1. Download document content from live official URL
    try:
        content_bytes = download_fn(url)
    except Exception as e:
        logger.error(f"Failed to download legal document from '{url}': {e}")
        http_status, fail_cat, err_str = _classify_download_exception(e)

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
            resolved_final_url = recovery.resolved_url or url
            recovery_notes = recovery.provenance_notes
            recovered = True
            verification_status = (
                "RECOVERED_BUNDLED_LOCAL"
                if (alternative_url or "").startswith("local://")
                else "RECOVERED_ALTERNATIVE"
            )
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
                    error_message=f"Download failed ({fail_cat}): {err_str}",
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
                existing.error_message = f"Download failed ({fail_cat}): {err_str}"
                existing.http_status = http_status
                existing.failure_category = fail_cat
                existing.download_attempts = (existing.download_attempts or 0) + 1
                existing.last_attempted_at = now
                existing.upload_reason = upload_hint
                existing.indexing_status = "NOT_INDEXED"
                existing.is_active = False
                db.commit()
                return {"status": "FAILED", "title": title, "url": url, "error": err_str, "failure_category": fail_cat}

    # 2. Content validation check & bounded HTML landing-page resolution (e.g. India Code)
    is_valid_pdf, validation_reason = is_valid_pdf_payload(content_bytes)
    if not is_valid_pdf and not recovered:
        from app.services.legal_recovery_service import (
            is_html_payload,
            resolve_html_landing_page_pdf,
            recover_from_alternative_official_source,
        )
        if is_html_payload(content_bytes):
            logger.info(f"URL '{url}' returned an HTML landing page; attempting bounded PDF link resolution...")
            landing_res = resolve_html_landing_page_pdf(
                landing_url=url,
                html_bytes=content_bytes,
                title=title,
                jurisdiction=jurisdiction,
                document_type=doc_type,
            )
            if landing_res.success and landing_res.content_bytes:
                content_bytes = landing_res.content_bytes
                resolved_final_url = landing_res.resolved_url or landing_res.candidate_url or url
                recovery_notes = landing_res.provenance_notes
                is_valid_pdf = True

        if not is_valid_pdf:
            logger.warning(f"Payload from '{url}' failed PDF check: {validation_reason}. Attempting alternative recovery...")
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
                resolved_final_url = recovery.resolved_url or url
                recovery_notes = recovery.provenance_notes
                recovered = True
                verification_status = (
                    "RECOVERED_BUNDLED_LOCAL"
                    if (alternative_url or "").startswith("local://")
                    else "RECOVERED_ALTERNATIVE"
                )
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

    # 2b. Verify extracted PDF identity matches expected legal instrument
    from app.services.legal_recovery_service import verify_pdf_document_identity
    id_ok, id_reason = verify_pdf_document_identity(
        content_bytes,
        expected_title=title,
        expected_doc_type=doc_type,
        expected_jurisdiction=jurisdiction,
    )
    if not id_ok:
        err_msg = f"Identity mismatch: {id_reason}"
        existing = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.source_url == url).first()
        upload_hint = "Downloaded PDF does not match the expected legal instrument. Use Manual Upload to supply the verified document."
        if not existing:
            failed_record = LegalKnowledgeSource(
                source_url=url,
                resolved_url=resolved_final_url,
                source_name=source_name,
                source_type=source_type,
                source_verification_status="IDENTITY_MISMATCH",
                document_title=title,
                jurisdiction=jurisdiction,
                document_type=doc_type,
                publication_date=pub_date,
                effective_date=eff_date,
                content_hash="IDENTITY_MISMATCH",
                repository_id=repository_id,
                processing_status="DOWNLOAD_FAILED",
                legal_review_status="PENDING_REVIEW",
                indexing_status="NOT_INDEXED",
                error_message=err_msg,
                http_status=200,
                failure_category="IDENTITY_MISMATCH",
                download_attempts=1,
                last_attempted_at=now,
                upload_reason=upload_hint,
                is_active=False,
            )
            db.add(failed_record)
            db.commit()
        else:
            existing.processing_status = "DOWNLOAD_FAILED"
            existing.source_verification_status = "IDENTITY_MISMATCH"
            existing.error_message = err_msg
            existing.http_status = 200
            existing.failure_category = "IDENTITY_MISMATCH"
            existing.download_attempts = (existing.download_attempts or 0) + 1
            existing.last_attempted_at = now
            existing.upload_reason = upload_hint
            existing.indexing_status = "NOT_INDEXED"
            existing.is_active = False
            db.commit()
        return {"status": "FAILED", "title": title, "url": url, "error": err_msg, "failure_category": "IDENTITY_MISMATCH"}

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
                    error_msg,
                ) = extract_and_clean_legal_pdf(
                    pdf_path=pdf_path,
                    title_or_stem=safe_name,
                    content_hash=content_hash,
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
                    error_msg,
                ) = extract_and_clean_legal_pdf(
                    pdf_path=pdf_path,
                    title_or_stem=safe_name,
                    content_hash=content_hash,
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
            existing_record.resolved_url = alternative_url or resolved_final_url or existing_record.resolved_url or url
            existing_record.source_verification_status = verification_status
            if recovered or recovery_notes:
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

    # 3b. Cross-URL duplicate detection by SHA-256 content_hash (Scenarios B, E, F)
    # Ignore failed/rejected rows (Scenario F: failed or rejected duplicates never mark active or skip valid discovery)
    cross_url_matches = (
        db.query(LegalKnowledgeSource)
        .filter(
            LegalKnowledgeSource.content_hash == content_hash,
            LegalKnowledgeSource.processing_status.in_(("EXTRACTED", "INDEXED")),
            LegalKnowledgeSource.legal_review_status != "REJECTED",
        )
        .order_by(desc(LegalKnowledgeSource.is_active), desc(LegalKnowledgeSource.id))
        .all()
    )
    if cross_url_matches:
        canonical = cross_url_matches[0]
        # Scenario E: Same hash with conflicting jurisdiction or document_type
        same_juris = (canonical.jurisdiction or "").strip().lower() == (jurisdiction or "").strip().lower()
        same_dtype = (canonical.document_type or "").strip().lower() == (doc_type or "").strip().lower()
        if same_juris and same_dtype:
            # Record alternative official URL provenance without duplicating DB/Chroma records
            if not canonical.alternative_source_url and canonical.source_url != url:
                canonical.alternative_source_url = url
                db.commit()
            logger.info(
                f"Cross-URL duplicate detected for '{url}' -> matches existing source id={canonical.id} "
                f"('{canonical.document_title}', hash={content_hash[:8]}). Skipping duplicate registration."
            )
            return {
                "status": "SKIPPED",
                "title": canonical.document_title,
                "url": url,
                "document_id": canonical.id,
                "legal_review_status": canonical.legal_review_status,
                "reason": "Cross-URL duplicate (identical SHA-256 content already registered)",
            }
        else:
            # Scenario E: Conflicting metadata -> flag for admin inspection without auto-merging or activating
            verification_status = "METADATA_CONFLICT"
            recovery_notes = (
                f"SHA-256 matches existing source id={canonical.id} ('{canonical.document_title}', "
                f"jurisdiction='{canonical.jurisdiction}', type='{canonical.document_type}'), "
                f"but discovered metadata differs (jurisdiction='{jurisdiction}', type='{doc_type}')."
            )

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
            error_msg,
        ) = extract_and_clean_legal_pdf(
            pdf_path=pdf_path,
            title_or_stem=safe_name,
            content_hash=content_hash,
        )
    except Exception as e:
        extraction_status = "FAILED"
        error_msg = f"Extraction failed: {str(e)}"

    record = LegalKnowledgeSource(
        source_url=url,
        resolved_url=alternative_url or resolved_final_url or url,
        source_name=source_name,
        source_type=source_type,
        source_verification_status=verification_status,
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
        upload_reason=recovery_notes,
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


def find_configured_seed_for_record(
    title: str,
    current_url: Optional[str] = None,
) -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
    """
    Find the matching configured seed and source metadata in APPROVED_OFFICIAL_SOURCES
    by exact URL first, then by normalized document title.
    """
    title_norm = (title or "").strip().lower()
    for src in APPROVED_OFFICIAL_SOURCES:
        sinfo = {"name": src["name"], "jurisdiction": src["jurisdiction"], "base_url": src["base_url"]}
        for seed in src.get("seeds", []):
            if current_url and seed.get("url") == current_url:
                return seed, sinfo
    for src in APPROVED_OFFICIAL_SOURCES:
        sinfo = {"name": src["name"], "jurisdiction": src["jurisdiction"], "base_url": src["base_url"]}
        for seed in src.get("seeds", []):
            if (seed.get("title") or "").strip().lower() == title_norm:
                return seed, sinfo
    return None


def sync_disabled_seeds_into_db(db: Session) -> int:
    """
    Synchronize disabled/speculative seeds from APPROVED_OFFICIAL_SOURCES with existing
    PostgreSQL records so they are clearly marked AUTOMATIC_RETRIEVAL_DISABLED instead of
    appearing as active retryable failures. Preserves historical records and manual upload.
    """
    disabled_titles = set()
    disabled_urls = set()
    for src in APPROVED_OFFICIAL_SOURCES:
        for seed in src.get("seeds", []):
            if seed.get("enabled") is False:
                disabled_titles.add((seed.get("title") or "").strip().lower())
                if seed.get("url"):
                    disabled_urls.add(seed["url"])

    if not disabled_titles and not disabled_urls:
        return 0

    candidates = db.query(LegalKnowledgeSource).filter(
        LegalKnowledgeSource.processing_status == "DOWNLOAD_FAILED"
    ).all()
    updated = 0
    for rec in candidates:
        title_match = (rec.document_title or "").strip().lower() in disabled_titles
        url_match = (rec.source_url or "") in disabled_urls
        if title_match or url_match:
            changed = False
            if rec.failure_category != "AUTOMATIC_RETRIEVAL_DISABLED":
                rec.failure_category = "AUTOMATIC_RETRIEVAL_DISABLED"
                changed = True
            if rec.source_verification_status != "UNVERIFIED_SEED":
                rec.source_verification_status = "UNVERIFIED_SEED"
                changed = True
            disabled_msg = (
                "Automatic retrieval disabled: speculative or unverified official source identity. "
                "Historical failure preserved; use Manual Upload if an official PDF is verified."
            )
            if rec.error_message != disabled_msg:
                rec.error_message = disabled_msg
                changed = True
            if changed:
                updated += 1
    if updated:
        db.commit()
    return updated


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
            if seed.get("enabled") is False:
                logger.info(
                    "Skipping disabled/unverified seed '%s' (%s).",
                    seed.get("title"),
                    seed.get("url"),
                )
                continue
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
