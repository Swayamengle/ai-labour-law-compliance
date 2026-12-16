import hashlib
import logging
import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import (
    BACKEND_ROOT,
    DOCUMENT_CLEANED_DIR,
    DOCUMENT_UPLOADS_DIR,
    EXTRACTED_TMP_DIR,
    cleanup_raw_extracted_file,
    resolve_backend_path,
)
from app.models.document import Document
from app.services.chunk_service import chunk_document
from app.services.embedding_service import generate_embeddings
from app.services.pdf_extractor import extract_text_from_pdf
from app.services.text_cleaner import clean_text
from app.services.vector_store_service import COLLECTION_NAME, store_document_chunks

logger = logging.getLogger(__name__)

EXTRACTED_DIR = EXTRACTED_TMP_DIR
CLEANED_DIR = DOCUMENT_CLEANED_DIR
UPLOAD_DIR = DOCUMENT_UPLOADS_DIR
MAX_FILE_SIZE = 30 * 1024 * 1024  # 30 MB limit


def _compute_bytes_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _compute_file_sha256(path: Path, chunk_size: int = 8192) -> Optional[str]:
    if not path.exists() or not path.is_file():
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk_size), b""):
            digest.update(block)
    return digest.hexdigest()


def _to_stored_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(BACKEND_ROOT.resolve()))
    except ValueError:
        return str(path)


def _find_user_duplicate_document(
    db: Session,
    user_id: int,
    file_size: int,
    content_hash: str,
) -> Optional[Document]:
    """
    Check if this same user already has an indexed document with identical content hash.
    Strictly scoped by user_id to preserve account isolation.
    """
    candidates = (
        db.query(Document)
        .filter(
            Document.user_id == user_id,
            Document.file_size == file_size,
            Document.extraction_status == "TEXT_EXTRACTED",
        )
        .order_by(Document.id.desc())
        .all()
    )
    for candidate in candidates:
        stored_upload = resolve_backend_path(candidate.file_path) if candidate.file_path else None
        if not stored_upload or _compute_file_sha256(stored_upload) != content_hash:
            continue
        if candidate.text_file_path:
            cleaned_path = resolve_backend_path(candidate.text_file_path)
            if not cleaned_path.exists() or cleaned_path.stat().st_size == 0:
                continue
        try:
            from app.services.vector_store_service import _get_collection
            collection = _get_collection(COLLECTION_NAME)
            existing_chunks = collection.get(where={"document_id": candidate.id}, include=[])
            if not existing_chunks.get("ids"):
                continue
        except Exception as exc:
            logger.debug("Skipping Chroma duplicate verification for doc %s: %s", candidate.id, exc)
        return candidate
    return None


def process_document_background(
    document_id: int,
    original_filename: str,
    destination_path: Path,
    unique_filename: str,
    user_id: int,
):
    from app.database.session import SessionLocal

    db = SessionLocal()
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            return

        document.extraction_status = "EXTRACTING_TEXT"
        db.commit()

        print("=" * 80)
        print("📑 Text Extraction (Background)")
        print("=" * 80)

        def update_progress(progress: int):
            try:
                scaled_progress = int(progress * 0.5)
                document.extraction_progress = scaled_progress
                db.commit()
            except Exception:
                pass

        original_filename_lower = original_filename.lower()
        is_image = any(original_filename_lower.endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".webp"])

        if is_image:
            from app.services.pdf_extractor import extract_text_from_image
            (
                text_file_path,
                page_count,
                extraction_status,
                digital_pages,
                ocr_pages,
                extraction_time,
            ) = extract_text_from_image(
                image_path=destination_path,
                filename_prefix=unique_filename,
                extracted_dir=EXTRACTED_TMP_DIR,
                progress_callback=update_progress,
            )
        else:
            (
                text_file_path,
                page_count,
                extraction_status,
                digital_pages,
                ocr_pages,
                extraction_time,
            ) = extract_text_from_pdf(
                pdf_path=destination_path,
                filename_prefix=unique_filename,
                extracted_dir=EXTRACTED_TMP_DIR,
                progress_callback=update_progress,
            )

        document.text_file_path = text_file_path
        document.page_count = page_count

        if extraction_status == "FAILED":
            document.extraction_status = "FAILED"
            db.commit()
            logger.warning(
                "Extraction failed for document_id=%s; keeping raw extracted temp file if present: %s",
                document_id,
                text_file_path,
            )
            return

        db.commit()

        if extraction_status == "TEXT_EXTRACTED" and text_file_path:
            try:
                extracted_file = resolve_backend_path(text_file_path)

                if not extracted_file.exists():
                    raise FileNotFoundError(f"Raw extracted temp file missing: {extracted_file}")

                with open(extracted_file, "r", encoding="utf-8") as f:
                    raw_text = f.read()

                cleaned_text = clean_text(raw_text)
                if not cleaned_text or not cleaned_text.strip():
                    raise ValueError(f"Cleaning yielded empty text for document_id={document_id}")

                content_hash = _compute_file_sha256(destination_path) or _compute_bytes_sha256(
                    cleaned_text.encode("utf-8")
                )
                DOCUMENT_CLEANED_DIR.mkdir(parents=True, exist_ok=True)
                cleaned_file = DOCUMENT_CLEANED_DIR / f"doc_{document.id}_{content_hash[:8]}.cleaned.txt"

                with open(cleaned_file, "w", encoding="utf-8") as f:
                    f.write(cleaned_text)

                if not cleaned_file.exists() or cleaned_file.stat().st_size == 0:
                    raise RuntimeError(f"Cleaned text file verification failed: {cleaned_file}")

                document.text_file_path = _to_stored_path(cleaned_file)
                document.extraction_status = "PROCESSING"
                document.extraction_progress = 60
                db.commit()

                chunks = chunk_document(cleaned_text)
                if not chunks:
                    raise ValueError(f"Chunking produced 0 chunks for document_id={document_id}")

                print("=" * 60)
                print(f"Document: {original_filename}")
                print(f"Chunks created: {len(chunks)}")

                for index, chunk in enumerate(chunks, start=1):
                    print(f"Chunk {index} -> {len(chunk)} characters")

                document.extraction_status = "GENERATING_EMBEDDINGS"
                document.extraction_progress = 80
                db.commit()

                embeddings = generate_embeddings(chunks)

                print(f"Embeddings generated: {len(embeddings)}")

                if embeddings:
                    print(f"Embedding dimension: {len(embeddings[0])}")

                print("=" * 60)

                document.extraction_status = "STORING_DOCUMENT"
                document.extraction_progress = 95
                db.commit()

                store_result = store_document_chunks(
                    document_id=document.id,
                    filename=original_filename,
                    user_id=user_id,
                    chunks=chunks,
                    embeddings=embeddings,
                )

                print(f"Stored {store_result['chunk_count']} chunk(s) in ChromaDB")

                document.extraction_status = "TEXT_EXTRACTED"
                document.extraction_progress = 100
                db.commit()

                cleanup_raw_extracted_file(extracted_file, stage=f"document:{document.id}")

            except Exception:
                logger.exception(
                    "Cleaning/chunking/indexing failed for document '%s' (id=%s); keeping raw extracted temp file at '%s'.",
                    original_filename,
                    document_id,
                    text_file_path,
                )
                document.extraction_status = "FAILED"
                db.commit()
    except Exception as e:
        logger.exception(f"Background processing failed for document {document_id}: {e}")
        try:
            document = db.query(Document).filter(Document.id == document_id).first()
            if document:
                document.extraction_status = "FAILED"
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


def save_upload_file(background_tasks: BackgroundTasks, file: UploadFile, db: Session, user_id: int) -> Document:
    original_filename = file.filename or "contract.pdf"
    file_ext = os.path.splitext(original_filename)[1].lower()

    allowed_extensions = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
    allowed_mime = {"application/pdf", "application/x-pdf", "image/png", "image/jpeg", "image/webp"}

    if file_ext not in allowed_extensions and file.content_type not in allowed_mime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF and image files are allowed."
        )

    DOCUMENT_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    DOCUMENT_CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    EXTRACTED_TMP_DIR.mkdir(parents=True, exist_ok=True)

    content = file.file.read()
    file_size = len(content)

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds the 30 MB limit."
        )

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty."
        )

    content_hash = _compute_bytes_sha256(content)
    existing_doc = _find_user_duplicate_document(
        db=db,
        user_id=user_id,
        file_size=file_size,
        content_hash=content_hash,
    )
    if existing_doc is not None:
        logger.info(
            "Reusing existing processed Document id=%s for user_id=%s (hash=%s).",
            existing_doc.id,
            user_id,
            content_hash[:8],
        )
        return existing_doc

    safe_basename = os.path.basename(original_filename).replace(" ", "_")
    unique_filename = f"{uuid.uuid4()}_{safe_basename}"
    destination_path = DOCUMENT_UPLOADS_DIR / unique_filename

    with open(destination_path, "wb") as f:
        f.write(content)

    relative_file_path = _to_stored_path(destination_path)

    print("=" * 80)
    print("📄 Upload Started")
    print("=" * 80)
    print(f"File : {original_filename}")
    print(f"Size : {file_size / (1024 * 1024):.2f} MB")
    print(f"User : {user_id}")

    document = Document(
        filename=unique_filename,
        original_filename=original_filename,
        file_path=relative_file_path,
        file_size=file_size,
        content_type=file.content_type or "application/octet-stream",
        text_file_path=None,
        page_count=None,
        extraction_status="PENDING",
        user_id=user_id
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    background_tasks.add_task(
        process_document_background,
        document_id=document.id,
        original_filename=original_filename,
        destination_path=destination_path,
        unique_filename=unique_filename,
        user_id=user_id
    )

    return document
