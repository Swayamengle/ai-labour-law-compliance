import os
import shutil
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.core.config import (
    BACKEND_ROOT,
    LEGAL_CLEANED_DIR,
    LEGAL_SOURCES_DIR,
    resolve_backend_path,
)
from app.auth.dependencies import get_admin_user, get_db
from app.models.user import User
from app.models.legal_source import LegalKnowledgeSource
from app.models.legal_repository import LegalRepository
from app.models.maintenance_log import MaintenanceJobLog
from app.schemas.legal_source import (
    LegalSourceResponse,
    DiscoverRequest,
    RejectActionRequest,
    ReconcileResponse,
    CoverageOverviewResponse,
)
from app.schemas.legal_repository import (
    LegalRepositoryCreate,
    LegalRepositoryUpdate,
    LegalRepositoryResponse,
    RepositoryStatusToggle,
)
from app.services.legal_repository_service import LegalRepositoryService
from app.services.legal_sources_config import list_approved_sources
from app.services.legal_discovery_service import (
    AUTOMATED_LEGAL_SOURCE_DIR,
    AUTOMATED_LEGAL_EXTRACTED_DIR,
    extract_and_clean_legal_pdf,
    run_legal_discovery,
    sync_bundled_registry_into_db,
    sync_disabled_seeds_into_db,
    find_configured_seed_for_record,
    ingest_single_official_document,
    compute_sha256,
    sanitize_filename,
    is_valid_pdf_payload,
)
from app.services.legal_review_service import (
    approve_legal_source,
    reject_legal_source,
    delete_legal_source,
    retry_indexing_document,
    reconcile_vector_index,
)
from app.services.legal_coverage_service import sync_and_get_coverage_catalogue
from app.services.maintenance_service import execute_maintenance_cycle
from app.services.legal_recovery_service import recover_from_alternative_official_source
from app.services.labour_law_ingest_service import (
    LABOUR_LAW_SOURCE_DIR,
    LABOUR_LAW_REGISTRY_PATH,
    LABOUR_LAW_EXTRACTED_DIR,
    delete_labour_law,
    _load_registry,
    _ingest_or_skip_single,
    _generate_document_id,
    _infer_metadata,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/admin/knowledge-base",
    tags=["Admin", "Knowledge Base"]
)

# In-memory progress tracking for the manual upload background ingestion task
ingestion_progress = {
    "is_running": False,
    "total": 0,
    "completed": 0,
    "remaining": 0,
    "current_file": None,
    "current_stage": None,
    "results": []
}

# In-memory progress tracking for automated discovery task
discovery_progress = {
    "is_running": False,
    "last_run": None,
    "current_source": None,
    "statistics": {},
    "results": [],
    "error": None,
}


def _resolve_and_validate_document_file(source: LegalKnowledgeSource) -> Path:
    """
    Validates local document existence and verifies path confinement to prevent traversal attacks.
    """
    if not source.file_path:
        raise HTTPException(status_code=404, detail="No stored document file recorded for this entry.")

    target = resolve_backend_path(source.file_path).resolve()
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail=f"Document file not found on disk at '{source.file_path}'.")

    # Confine to approved application storage directories to prevent traversal
    allowed_roots = [
        LEGAL_SOURCES_DIR.resolve(),
        Path(LABOUR_LAW_SOURCE_DIR).resolve(),
        Path(AUTOMATED_LEGAL_SOURCE_DIR).resolve(),
        (BACKEND_ROOT / "app" / "knowledge_base").resolve(),
        (BACKEND_ROOT / "downloads").resolve(),
    ]

    is_safe = any(
        target == root or root in target.parents
        for root in allowed_roots
    )
    if not is_safe:
        logger.warning(f"Unauthorized file access attempt: {target} outside {allowed_roots}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: Document path is outside permitted repository storage."
        )

    return target


# =====================================================================
# OFFICIAL REPOSITORIES MANAGEMENT ENDPOINTS
# =====================================================================

@router.get("/official-sources")
def get_approved_official_sources(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    """
    Returns database-persisted official repositories with current document counts.
    Preserves backward compatibility with legacy ApprovedOfficialSource shape.
    """
    repos = LegalRepositoryService.list_repositories(db=db, include_archived=False)
    output = []
    for r in repos:
        output.append({
            "id": r.repo_key or f"repo_{r.id}",
            "repo_id": r.id,
            "name": r.name,
            "authority": r.organization,
            "base_url": r.base_url,
            "jurisdiction": r.jurisdiction,
            "jurisdiction_region": r.jurisdiction_region,
            "document_category": r.source_category,
            "description": r.description or "",
            "seed_count": r.document_count,
            "is_enabled": r.is_enabled,
            "verification_status": r.verification_status,
            "is_archived": r.is_archived,
        })
    return output


@router.get("/repositories", response_model=List[LegalRepositoryResponse])
def list_repositories(
    include_archived: bool = Query(False),
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """List all official legal repositories."""
    return LegalRepositoryService.list_repositories(db=db, include_archived=include_archived)


@router.post("/repositories", response_model=LegalRepositoryResponse, status_code=status.HTTP_201_CREATED)
def create_repository(
    repo_in: LegalRepositoryCreate,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Add a new official legal repository with URL normalization and SSRF validation."""
    try:
        return LegalRepositoryService.create_repository(db=db, repo_in=repo_in)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Failed to create repository")
        raise HTTPException(status_code=500, detail=f"Failed to create repository: {str(e)}")


@router.get("/repositories/{repo_id}", response_model=LegalRepositoryResponse)
def get_repository_detail(
    repo_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Get single repository by ID."""
    repo = LegalRepositoryService.get_repository(db=db, repo_id=repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo


@router.put("/repositories/{repo_id}", response_model=LegalRepositoryResponse)
def update_repository(
    repo_id: int,
    repo_in: LegalRepositoryUpdate,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Update repository metadata with URL re-validation."""
    try:
        return LegalRepositoryService.update_repository(db=db, repo_id=repo_id, repo_in=repo_in)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"Failed to update repository {repo_id}")
        raise HTTPException(status_code=500, detail=f"Failed to update repository: {str(e)}")


@router.patch("/repositories/{repo_id}/status", response_model=LegalRepositoryResponse)
def toggle_repository_status(
    repo_id: int,
    status_in: RepositoryStatusToggle,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Enable or disable a repository for automated discovery."""
    try:
        return LegalRepositoryService.toggle_repository_status(db=db, repo_id=repo_id, is_enabled=status_in.is_enabled)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/repositories/{repo_id}")
def archive_repository(
    repo_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """
    Safely archive/remove a repository without deleting its documents or historical provenance.
    """
    try:
        archived_repo = LegalRepositoryService.archive_repository(db=db, repo_id=repo_id)
        return {
            "message": f"Repository '{archived_repo.name}' safely archived.",
            "repository": LegalRepositoryResponse.model_validate(archived_repo),
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/repositories/{repo_id}/verify")
def verify_repository_url(
    repo_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Verify live reachability of repository website safely."""
    try:
        result = LegalRepositoryService.verify_repository_url(db=db, repo_id=repo_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Verification failed: {str(e)}")


# =====================================================================
# AUTOMATED DISCOVERY & SOURCE MANAGEMENT ENDPOINTS
# =====================================================================

def _run_discovery_background(source_ids: Optional[List[str]] = None):
    """Worker function for background legal discovery."""
    global discovery_progress
    from app.database.session import SessionLocal
    db = SessionLocal()
    discovery_progress["is_running"] = True
    discovery_progress["error"] = None
    try:
        res = run_legal_discovery(db=db, source_ids=source_ids)
        discovery_progress["last_run"] = res.get("timestamp")
        discovery_progress["statistics"] = res.get("statistics", {})
        discovery_progress["results"] = res.get("results", [])
    except Exception as e:
        logger.exception("Error during automated legal discovery.")
        discovery_progress["error"] = str(e)
    finally:
        discovery_progress["is_running"] = False
        db.close()


@router.post("/discover")
def trigger_legal_discovery(
    background_tasks: BackgroundTasks,
    request: Optional[DiscoverRequest] = None,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """
    Trigger automated discovery and ingestion across enabled official Indian legal repositories.
    Runs asynchronously and updates discovery progress.
    """
    global discovery_progress
    if discovery_progress["is_running"]:
        raise HTTPException(status_code=400, detail="Automated legal discovery is already running.")

    source_ids = request.source_ids if request else None
    background_tasks.add_task(_run_discovery_background, source_ids)
    return {"message": "Automated legal discovery started in the background."}


@router.get("/discover/status")
def get_discovery_status(admin_user: User = Depends(get_admin_user)):
    """Returns the current automated discovery execution status and results."""
    return discovery_progress


@router.get("/sources", response_model=List[LegalSourceResponse])
def get_legal_sources(
    jurisdiction: Optional[str] = Query(None),
    document_type: Optional[str] = Query(None),
    legal_review_status: Optional[str] = Query(None),
    processing_status: Optional[str] = Query(None),
    indexing_status: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """
    Lists discovered and managed Indian employment law sources with rich metadata.
    Automatically syncs bundled sources on initial read if needed.
    """
    sync_bundled_registry_into_db(db)
    sync_disabled_seeds_into_db(db)

    query = db.query(LegalKnowledgeSource)

    if jurisdiction and jurisdiction.lower() != "all":
        query = query.filter(LegalKnowledgeSource.jurisdiction.ilike(f"%{jurisdiction}%"))
    if document_type and document_type.lower() != "all":
        query = query.filter(LegalKnowledgeSource.document_type == document_type)
    if legal_review_status and legal_review_status.lower() != "all":
        query = query.filter(LegalKnowledgeSource.legal_review_status == legal_review_status)
        # Failed or unextracted downloads must not appear as review-ready in the PENDING_REVIEW queue
        if legal_review_status == "PENDING_REVIEW" and not processing_status:
            query = query.filter(LegalKnowledgeSource.processing_status == "EXTRACTED")
    if processing_status and processing_status.lower() != "all":
        query = query.filter(LegalKnowledgeSource.processing_status == processing_status)
    if indexing_status and indexing_status.lower() != "all":
        query = query.filter(LegalKnowledgeSource.indexing_status == indexing_status)
    if is_active is not None:
        query = query.filter(LegalKnowledgeSource.is_active == is_active)
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            (LegalKnowledgeSource.document_title.ilike(search_filter)) |
            (LegalKnowledgeSource.source_name.ilike(search_filter)) |
            (LegalKnowledgeSource.source_url.ilike(search_filter))
        )

    records = query.order_by(desc(LegalKnowledgeSource.created_at)).all()
    return records


@router.get("/sources/{source_id}")
def get_single_legal_source(
    source_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Returns detailed legal source metadata, including version history."""
    source = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Legal source not found.")

    version_history = []
    curr = source
    while curr:
        version_history.append({
            "id": curr.id,
            "version": curr.version,
            "document_title": curr.document_title,
            "content_hash": curr.content_hash,
            "legal_review_status": curr.legal_review_status,
            "indexing_status": curr.indexing_status,
            "is_active": curr.is_active,
            "retrieval_date": curr.retrieval_date,
        })
        if curr.previous_version_id:
            curr = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == curr.previous_version_id).first()
        else:
            break

    return {
        "source": LegalSourceResponse.model_validate(source),
        "version_history": version_history,
    }


# =====================================================================
# SECURE STORED DOCUMENT VIEW & DOWNLOAD ENDPOINTS
# =====================================================================

@router.get("/documents/{source_id}/view")
def view_stored_document(
    source_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Safely stream stored legal document for in-browser PDF viewing."""
    source = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Document record not found.")

    file_path = _resolve_and_validate_document_file(source)
    filename = Path(source.file_path).name if source.file_path else f"{source.document_title}.pdf"
    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.get("/documents/{source_id}/download")
def download_stored_document(
    source_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Safely download stored legal document as attachment."""
    source = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Document record not found.")

    file_path = _resolve_and_validate_document_file(source)
    filename = Path(source.file_path).name if source.file_path else f"{source.document_title}.pdf"
    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=filename,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# =====================================================================
# LEGAL REVIEW & VECTOR INDEXING LIFECYCLE ENDPOINTS
# =====================================================================

@router.post("/sources/{source_id}/approve")
def approve_legal_document(
    source_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """
    Approves a legal document for inclusion in the active knowledge base.
    Decouples legal approval from ChromaDB indexing status.
    """
    try:
        return approve_legal_source(db=db, source_id=source_id, admin_user=admin_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"Approval failed for source {source_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Approval failed: {str(e)}")


@router.post("/sources/{source_id}/reject")
def reject_legal_document(
    source_id: int,
    request: Optional[RejectActionRequest] = None,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """
    Rejects a legal document and removes any chunks from the active knowledge base.
    """
    try:
        reason = request.reason if request else None
        return reject_legal_source(db=db, source_id=source_id, admin_user=admin_user, reason=reason)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception(f"Rejection failed for source {source_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Rejection failed: {str(e)}")


@router.delete("/sources/{source_id}")
def delete_legal_source_entry(
    source_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Permanently deletes a legal source record, physical files, and ChromaDB chunks."""
    try:
        return delete_legal_source(db=db, source_id=source_id, admin_user=admin_user)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception(f"Delete failed for source {source_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")


@router.get("/active-index", response_model=List[LegalSourceResponse])
def get_verified_active_index(
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """
    Returns only documents that are genuinely active and verified as indexed in ChromaDB.
    """
    records = (
        db.query(LegalKnowledgeSource)
        .filter(
            LegalKnowledgeSource.is_active == True,
            LegalKnowledgeSource.indexing_status == "INDEXED",
        )
        .order_by(desc(LegalKnowledgeSource.updated_at))
        .all()
    )
    return records


@router.post("/sources/{source_id}/retry-index")
def retry_document_indexing(
    source_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Retry ChromaDB vector indexing for an approved document."""
    try:
        return retry_indexing_document(db=db, source_id=source_id, admin_user=admin_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"Retry indexing failed for {source_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Retry indexing failed: {str(e)}")


@router.post("/reconcile")
def run_vector_index_reconciliation(
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Reconciles canonical database status with active ChromaDB vectors."""
    try:
        return reconcile_vector_index(db=db)
    except Exception as e:
        logger.exception("Reconciliation failed")
        raise HTTPException(status_code=500, detail=f"Reconciliation failed: {str(e)}")


@router.post("/sources/{source_id}/retry-download")
def retry_source_download(
    source_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Retry download and text extraction for a failed legal source."""
    source = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found.")
    if not source.source_url:
        raise HTTPException(status_code=400, detail="Source has no external URL to download.")

    match = find_configured_seed_for_record(source.document_title, source.source_url)
    target_url = source.source_url
    if match:
        seed_cfg, _ = match
        if seed_cfg.get("enabled") is False or source.failure_category == "AUTOMATIC_RETRIEVAL_DISABLED":
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Automatic retrieval is disabled for '{source.document_title}' because its official "
                    f"document identity could not be verified. Use Manual Upload if you have an authentic PDF."
                ),
            )
        if seed_cfg.get("url") and seed_cfg["url"] != source.source_url:
            target_url = seed_cfg["url"]
            source.source_url = target_url
            db.commit()

    res = ingest_single_official_document(
        db=db,
        url=target_url,
        title=source.document_title,
        source_name=source.source_name,
        jurisdiction=source.jurisdiction,
        doc_type=source.document_type,
        pub_date=source.publication_date,
        eff_date=source.effective_date,
        source_type=source.source_type or "OFFICIAL_WEB",
        repository_id=source.repository_id,
    )
    return res


# =====================================================================
# EXISTING MANUAL REGISTRY & UPLOAD ENDPOINTS (PRESERVED)
# =====================================================================

@router.get("")
def get_knowledge_base(admin_user: User = Depends(get_admin_user)):
    """Returns the current labour law registry."""
    try:
        return _load_registry()
    except Exception as e:
        logger.error(f"Failed to read registry: {e}")
        return {}


@router.post("/upload")
def upload_labour_laws(
    files: List[UploadFile] = File(...),
    admin_user: User = Depends(get_admin_user)
):
    """Uploads multiple PDFs to the labour law source directory, skipping duplicates."""
    import hashlib
    LABOUR_LAW_SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    registry = _load_registry()
    saved_files = []
    skipped_files = []
    
    for file in files:
        if not file.filename.lower().endswith(".pdf"):
            continue
        
        content = file.file.read()
        file_hash = hashlib.sha256(content).hexdigest()
        
        # Check against registry by filename or content hash
        existing_entry = registry.get(file.filename)
        if existing_entry is not None and existing_entry.get("sha256") == file_hash:
            skipped_files.append({
                "filename": file.filename,
                "chunk_count": existing_entry.get("chunk_count", 0),
                "extraction_status": existing_entry.get("extraction_status", "UNKNOWN")
            })
            continue

        dup_by_hash = next((e for e in registry.values() if e.get("sha256") == file_hash), None)
        if dup_by_hash is not None:
            skipped_files.append({
                "filename": file.filename,
                "chunk_count": dup_by_hash.get("chunk_count", 0),
                "extraction_status": dup_by_hash.get("extraction_status", "UNKNOWN")
            })
            continue

        file_path = LEGAL_SOURCES_DIR / file.filename
        with open(file_path, "wb") as buffer:
            buffer.write(content)
        saved_files.append(file.filename)
        
    return {
        "message": f"Processed {len(files)} files.",
        "saved_files": saved_files,
        "skipped_files": skipped_files
    }


def run_ingestion_task():
    """Background task to run manual ingestion and update progress."""
    global ingestion_progress
    
    if not LABOUR_LAW_SOURCE_DIR.exists():
        ingestion_progress["is_running"] = False
        return
        
    pdf_paths = sorted(LABOUR_LAW_SOURCE_DIR.rglob("*.pdf"))
    if not pdf_paths:
        ingestion_progress["is_running"] = False
        return
        
    ingestion_progress["is_running"] = True
    ingestion_progress["total"] = len(pdf_paths)
    ingestion_progress["completed"] = 0
    ingestion_progress["remaining"] = len(pdf_paths)
    ingestion_progress["results"] = []
    
    registry = _load_registry()
    
    for pdf_path in pdf_paths:
        ingestion_progress["current_file"] = pdf_path.name
        ingestion_progress["current_stage"] = "Extracting/Processing"
        
        try:
            result = _ingest_or_skip_single(pdf_path, registry)
        except Exception as e:
            logger.exception(f"Unexpected failure processing '{pdf_path.name}'.")
            result = {
                "filename": pdf_path.name,
                "document_id": _generate_document_id(pdf_path),
                "extraction_status": "FAILED",
                "page_count": 0,
                "chunk_count": 0,
                "metadata": _infer_metadata(pdf_path),
                "status": "FAILED",
                "error": str(e),
            }
            
        ingestion_progress["results"].append(result)
        ingestion_progress["completed"] += 1
        ingestion_progress["remaining"] -= 1

    ingestion_progress["is_running"] = False
    ingestion_progress["current_file"] = None
    ingestion_progress["current_stage"] = "Completed"


@router.post("/ingest")
def start_ingestion(
    background_tasks: BackgroundTasks,
    admin_user: User = Depends(get_admin_user)
):
    """Triggers the background manual ingestion process."""
    global ingestion_progress
    if ingestion_progress["is_running"]:
        raise HTTPException(status_code=400, detail="Ingestion is already running.")
        
    background_tasks.add_task(run_ingestion_task)
    return {"message": "Ingestion started in the background."}


@router.get("/ingest/status")
def get_ingestion_status(admin_user: User = Depends(get_admin_user)):
    """Returns the current manual ingestion progress."""
    return ingestion_progress


@router.delete("/{document_id}")
def delete_knowledge_base_pdf(
    document_id: int,
    admin_user: User = Depends(get_admin_user)
):
    """Deletes a labour law PDF from ChromaDB, registry, and filesystem."""
    try:
        # Delete from ChromaDB and registry
        result = delete_labour_law(document_id)
        
        # Delete physical file if it exists
        registry_key = result.get("registry_key")
        if registry_key:
            physical_path = LEGAL_SOURCES_DIR / registry_key
            if physical_path.exists():
                physical_path.unlink()
                logger.info(f"Deleted physical file {physical_path}")

            # Delete cleaned and temp extracted txt files if they exist
            try:
                stem = Path(registry_key).stem
                if LEGAL_CLEANED_DIR.exists():
                    for cleaned_file in LEGAL_CLEANED_DIR.glob(f"*{stem.lower()[:30]}*.cleaned.txt"):
                        cleaned_file.unlink()
                extracted_path = LABOUR_LAW_EXTRACTED_DIR / f"labourlaw_{stem}.txt"
                if extracted_path.exists():
                    extracted_path.unlink()
                    logger.info(f"Deleted extracted file {extracted_path}")
            except Exception as e:
                logger.warning(f"Failed to delete extracted/cleaned file for {registry_key}: {e}")
                
        return {"message": "Document successfully deleted.", "result": result}
    except Exception as e:
        logger.error(f"Failed to delete document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================================
# SAFE MANUAL UPLOAD FALLBACK ENDPOINT (Section 5)
# =====================================================================

@router.post("/sources/upload", response_model=LegalSourceResponse)
async def upload_manual_legal_document(
    file: UploadFile = File(...),
    document_title: str = Form(...),
    authority: Optional[str] = Form(None),
    jurisdiction: str = Form(...),
    jurisdiction_region: Optional[str] = Form(None),
    document_type: str = Form(...),
    source_url: Optional[str] = Form(None),
    publication_date: Optional[str] = Form(None),
    effective_date: Optional[str] = Form(None),
    gazette_notification_number: Optional[str] = Form(None),
    upload_reason: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    """
    Safely uploads a missing legal document (PDF) to the knowledge base.
    Validates magic bytes (%PDF-), 50MB size limit, computes SHA-256 hash,
    runs PyMuPDF text extraction, and places record in PENDING_REVIEW queue.
    Never auto-approves or activates without explicit legal review.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files (.pdf) are supported.")

    content = await file.read()
    if len(content) > 52428800:
        raise HTTPException(status_code=400, detail="File exceeds maximum allowed size of 50 MB.")

    is_valid, reason = is_valid_pdf_payload(content)
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Invalid PDF content: {reason}")

    content_hash = compute_sha256(content)
    # Prevent duplicate records with identical content hash
    dup = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.content_hash == content_hash).first()
    if dup:
        raise HTTPException(
            status_code=409,
            detail=f"Duplicate document already exists with ID {dup.id} ('{dup.document_title}')."
        )

    sources_dir = Path(LEGAL_SOURCES_DIR)
    sources_dir.mkdir(parents=True, exist_ok=True)

    safe_title = sanitize_filename(document_title)
    saved_pdf = sources_dir / f"{safe_title}_{content_hash[:8]}.pdf"
    with open(saved_pdf, "wb") as f:
        f.write(content)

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
            pdf_path=saved_pdf,
            title_or_stem=f"manual_{safe_title}",
            content_hash=content_hash,
        )
    except Exception as e:
        extraction_status = "FAILED"
        error_msg = f"Extraction failed: {str(e)}"

    source_record = LegalKnowledgeSource(
        source_url=source_url,
        resolved_url=source_url,
        source_name=authority or "Manual Administrative Upload",
        source_type="MANUAL_UPLOAD",
        source_verification_status="UNVERIFIED",
        document_title=document_title,
        jurisdiction=jurisdiction,
        document_type=document_type,
        publication_date=publication_date,
        effective_date=effective_date,
        content_hash=content_hash,
        local_document_ref=f"doc_manual_{safe_title[:40]}_{content_hash[:8]}",
        file_path=str(saved_pdf),
        extracted_text_path=str(text_file_path) if text_file_path else None,
        gazette_notification_number=gazette_notification_number,
        issuing_authority=authority,
        upload_reason=upload_reason or "Administrator manual upload fallback",
        version=1,
        processing_status="EXTRACTED" if extraction_status == "TEXT_EXTRACTED" else "EXTRACTION_FAILED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        error_message=error_msg,
        page_count=page_count,
        chunk_count=0,
        is_active=False,
    )
    db.add(source_record)
    db.commit()
    db.refresh(source_record)
    logger.info(f"Admin '{admin_user.username}' manually uploaded legal source '{document_title}' (id={source_record.id}).")
    return source_record


# =====================================================================
# LEGAL COVERAGE CATALOGUE ENDPOINT (Section 6)
# =====================================================================

@router.get("/coverage", response_model=CoverageOverviewResponse)
def get_legal_coverage_overview(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    """
    Returns the Indian labour law compliance coverage catalogue,
    identifying mandatory statutory requirements, verified indexed laws, and gaps.
    """
    return sync_and_get_coverage_catalogue(db=db)


# =====================================================================
# AUTONOMOUS MAINTENANCE ENDPOINTS (Section 7)
# =====================================================================

@router.post("/maintenance/run")
def trigger_maintenance_cycle(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    """
    Triggers an autonomous legal knowledge base maintenance cycle:
    re-attempts failed downloads with alternative recovery,
    reconciles ChromaDB vectors, and syncs coverage requirements.
    """
    return execute_maintenance_cycle(db=db, triggered_by=f"Admin: {admin_user.username}")


@router.get("/maintenance/status")
def get_maintenance_history(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    """Returns the latest maintenance job logs."""
    logs = db.query(MaintenanceJobLog).order_by(desc(MaintenanceJobLog.started_at)).limit(5).all()
    return logs


# =====================================================================
# TARGETED ALTERNATIVE-SOURCE RECOVERY ENDPOINT (Section 3)
# =====================================================================

@router.post("/sources/{source_id}/recover")
def recover_single_failed_source(
    source_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    """
    Triggers autonomous Alternative-Source Recovery for a specific failed legal document.
    Searches other trusted official repositories for matching legal instruments.
    """
    source = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Legal source not found.")

    recovery = recover_from_alternative_official_source(
        title=source.document_title,
        jurisdiction=source.jurisdiction,
        document_type=source.document_type,
        failed_url=source.source_url or "",
        db=db,
    )

    if not recovery.success or not recovery.content_bytes:
        raise HTTPException(
            status_code=404,
            detail=recovery.failure_reason or "Alternative official source not found. Use Manual Upload."
        )

    # Process recovered bytes safely
    safe_name = sanitize_filename(f"{source.document_title}_recovered")
    content_hash = compute_sha256(recovery.content_bytes)
    pdf_path = Path(LEGAL_SOURCES_DIR) / f"{safe_name}.pdf"
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with open(pdf_path, "wb") as f:
        f.write(recovery.content_bytes)

    (text_file, pages, ext_status, _) = extract_and_clean_legal_pdf(
        pdf_path=pdf_path,
        title_or_stem=safe_name,
        content_hash=content_hash,
    )

    source.content_hash = content_hash
    source.file_path = str(pdf_path)
    source.extracted_text_path = str(text_file) if text_file else None
    source.resolved_url = recovery.resolved_url or recovery.candidate_url
    source.alternative_source_url = recovery.candidate_url
    source.source_verification_status = "RECOVERED_ALTERNATIVE"
    source.processing_status = "EXTRACTED" if ext_status == "TEXT_EXTRACTED" else "EXTRACTION_FAILED"
    source.error_message = recovery.provenance_notes
    source.http_status = 200
    source.failure_category = None
    source.page_count = pages
    db.commit()
    db.refresh(source)

    return {
        "message": f"Successfully recovered document from alternative official source: {recovery.candidate_url}",
        "source": source,
    }
