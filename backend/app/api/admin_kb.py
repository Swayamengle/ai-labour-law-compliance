import os
import shutil
import json
from pathlib import Path
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks

from app.auth.dependencies import get_admin_user
from app.models.user import User
from app.services.labour_law_ingest_service import (
    LABOUR_LAW_SOURCE_DIR,
    LABOUR_LAW_REGISTRY_PATH,
    LABOUR_LAW_EXTRACTED_DIR,
    delete_labour_law,
    _load_registry,
    _ingest_or_skip_single,
    _generate_document_id,
    _infer_metadata
)
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/admin/knowledge-base",
    tags=["Admin", "Knowledge Base"]
)

# In-memory progress tracking for the background ingestion task
ingestion_progress = {
    "is_running": False,
    "total": 0,
    "completed": 0,
    "remaining": 0,
    "current_file": None,
    "current_stage": None,
    "results": []
}

@router.get("")
def get_knowledge_base(admin_user: User = Depends(get_admin_user)):
    """Returns the current labour law registry."""
    if not LABOUR_LAW_REGISTRY_PATH.exists():
        return {}
    try:
        with open(LABOUR_LAW_REGISTRY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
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
        
        # Check against registry
        existing_entry = registry.get(file.filename)
        if existing_entry is not None and existing_entry.get("sha256") == file_hash:
            skipped_files.append({
                "filename": file.filename,
                "chunk_count": existing_entry.get("chunk_count", 0),
                "extraction_status": existing_entry.get("extraction_status", "UNKNOWN")
            })
            continue
        
        file_path = LABOUR_LAW_SOURCE_DIR / file.filename
        with open(file_path, "wb") as buffer:
            buffer.write(content)
        saved_files.append(file.filename)
        
    return {
        "message": f"Processed {len(files)} files.",
        "saved_files": saved_files,
        "skipped_files": skipped_files
    }

def run_ingestion_task():
    """Background task to run ingestion and update progress."""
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
    """Triggers the background ingestion process."""
    global ingestion_progress
    if ingestion_progress["is_running"]:
        raise HTTPException(status_code=400, detail="Ingestion is already running.")
        
    background_tasks.add_task(run_ingestion_task)
    return {"message": "Ingestion started in the background."}

@router.get("/ingest/status")
def get_ingestion_status(admin_user: User = Depends(get_admin_user)):
    """Returns the current ingestion progress."""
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
            physical_path = LABOUR_LAW_SOURCE_DIR / registry_key
            if physical_path.exists():
                physical_path.unlink()
                logger.info(f"Deleted physical file {physical_path}")
                
            # Delete extracted txt file if it exists
            try:
                stem = Path(registry_key).stem
                extracted_path = LABOUR_LAW_EXTRACTED_DIR / f"labourlaw_{stem}.txt"
                if extracted_path.exists():
                    extracted_path.unlink()
                    logger.info(f"Deleted extracted file {extracted_path}")
            except Exception as e:
                logger.warning(f"Failed to delete extracted file for {registry_key}: {e}")
                
        return {"message": "Document successfully deleted.", "result": result}
    except Exception as e:
        logger.error(f"Failed to delete document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
