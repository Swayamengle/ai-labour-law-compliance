import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.models.document import Document
from app.services.pdf_extractor import extract_text_from_pdf
import logging

from app.services.chunk_service import chunk_document
from app.services.embedding_service import generate_embeddings
from app.services.vector_store_service import store_document_chunks

logger = logging.getLogger(__name__)

EXTRACTED_DIR = Path("extracted")
CLEANED_DIR = Path("cleaned")

# Project-relative upload directory (backend/uploads/)
UPLOAD_DIR = Path("uploads")
MAX_FILE_SIZE = 30 * 1024 * 1024  # 30 MB limit


from fastapi import BackgroundTasks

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
        # Fetch document to update status to EXTRACTING_TEXT
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            return
        
        document.extraction_status = "EXTRACTING_TEXT"
        db.commit()

        # Step 1: Extract text
        print("=" * 80)
        print("📑 Text Extraction (Background)")
        print("=" * 80)

        def update_progress(progress: int):
            try:
                # Scale extraction from 0-100% to 0-50% of total pipeline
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
                progress_callback=update_progress,
            )
        
        document.text_file_path = text_file_path
        document.page_count = page_count
        
        if extraction_status == "FAILED":
            document.extraction_status = "FAILED"
            db.commit()
            return

        # Keep extraction_status as EXTRACTING_TEXT while we do chunking/embedding
        db.commit()

        # Step 2: Clean + Chunk extracted text (Preparation for RAG)
        if extraction_status == "TEXT_EXTRACTED" and text_file_path:
            try:
                extracted_file = Path(text_file_path)

                if extracted_file.exists():
                    with open(extracted_file, "r", encoding="utf-8") as f:
                        raw_text = f.read()

                    # Clean the extracted text
                    cleaned_text = raw_text

                    # Save the cleaned version
                    cleaned_file = CLEANED_DIR / f"{unique_filename}.cleaned.txt"

                    with open(cleaned_file, "w", encoding="utf-8") as f:
                        f.write(cleaned_text)

                    # Chunk the cleaned text
                    document.extraction_status = "PROCESSING"
                    document.extraction_progress = 60
                    db.commit()
                    
                    chunks = chunk_document(cleaned_text)

                    print("=" * 60)
                    print(f"Document: {original_filename}")
                    print(f"Chunks created: {len(chunks)}")

                    for index, chunk in enumerate(chunks, start=1):
                           print(f"Chunk {index} -> {len(chunk)} characters")

                    # Generate embeddings
                    document.extraction_status = "GENERATING_EMBEDDINGS"
                    document.extraction_progress = 80
                    db.commit()
                    
                    embeddings = generate_embeddings(chunks)

                    print(f"Embeddings generated: {len(embeddings)}")

                    if embeddings:
                          print(f"Embedding dimension: {len(embeddings[0])}")
                    
                    print("=" * 60)
                    
                    # Store chunks + embeddings in ChromaDB using the real document ID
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
                    
                    # Mark document as fully ready ONLY after embeddings are stored
                    document.extraction_status = "TEXT_EXTRACTED"
                    document.extraction_progress = 100
                    db.commit()

            except Exception:
                logger.exception(
                    "Chunk generation failed for document '%s'",
                    original_filename,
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
        except:
            pass
    finally:
        db.close()


def save_upload_file(background_tasks: BackgroundTasks, file: UploadFile, db: Session, user_id: int) -> Document:
    original_filename = file.filename or "contract.pdf"
    file_ext = os.path.splitext(original_filename)[1].lower()

    allowed_extensions = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
    allowed_mime = {"application/pdf", "application/x-pdf", "image/png", "image/jpeg", "image/webp"}

    # Validate PDF/Image extension and content type
    if file_ext not in allowed_extensions and file.content_type not in allowed_mime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF and image files are allowed."
        )

    # Ensure upload directory exists
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)

    # Generate unique stored filename to prevent collisions
    safe_basename = os.path.basename(original_filename).replace(" ", "_")
    unique_filename = f"{uuid.uuid4()}_{safe_basename}"
    destination_path = UPLOAD_DIR / unique_filename

    # Read and save file content while checking file size limit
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

    with open(destination_path, "wb") as f:
        f.write(content)

    # Store relative path in database
    relative_file_path = str(Path("uploads") / unique_filename)
    
    print("=" * 80)
    print("📄 Upload Started")
    print("=" * 80)
    print(f"File : {original_filename}")
    print(f"Size : {file_size / (1024 * 1024):.2f} MB")
    print(f"User : {user_id}")

    # Create document record synchronously with PENDING status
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
    
    # Schedule background processing
    background_tasks.add_task(
        process_document_background,
        document_id=document.id,
        original_filename=original_filename,
        destination_path=destination_path,
        unique_filename=unique_filename,
        user_id=user_id
    )

    return document