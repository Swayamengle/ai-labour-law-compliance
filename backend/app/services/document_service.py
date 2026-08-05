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
MAX_FILE_SIZE = 150 * 1024 * 1024  # 10 MB limit


def save_upload_file(file: UploadFile, db: Session, user_id: int) -> Document:
    original_filename = file.filename or "contract.pdf"
    file_ext = os.path.splitext(original_filename)[1].lower()

    chunks = []
    embeddings = []

    # Validate PDF extension and content type
    if file_ext != ".pdf" and file.content_type not in ["application/pdf", "application/x-pdf"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF documents are allowed."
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
            detail="File size exceeds the 10 MB limit."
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

    # Step 1: Extract text via the page-level PyMuPDF/PaddleOCR strategy.
    # Each page is classified once and extracted exactly one way, so OCR
    # (when needed) already happened per-page inside extract_text_from_pdf -
    # there is no separate whole-document OCR fallback step anymore.
    print("=" * 80)
    print("📄 Upload Started")
    print("=" * 80)
    print(f"File : {original_filename}")
    print(f"Size : {file_size / (1024 * 1024):.2f} MB")
    print(f"User : {user_id}")

    print()
    print("=" * 80)
    print("📑 Text Extraction")
    print("=" * 80)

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
    )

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
                chunks = chunk_document(cleaned_text)

                print("=" * 60)
                print(f"Document: {original_filename}")
                print(f"Chunks created: {len(chunks)}")

                for index, chunk in enumerate(chunks, start=1):
                       print(f"Chunk {index} -> {len(chunk)} characters")

                # Generate embeddings
                embeddings = generate_embeddings(chunks)

                print(f"Embeddings generated: {len(embeddings)}")

                if embeddings:
                      print(f"Embedding dimension: {len(embeddings[0])}")
                
                print("=" * 60)

        except Exception:
            logger.exception(
                "Chunk generation failed for document '%s'",
                original_filename,
            )
    document = Document(
        filename=unique_filename,
        original_filename=original_filename,
        file_path=relative_file_path,
        file_size=file_size,
        content_type=file.content_type or "application/pdf",
        text_file_path=text_file_path,
        page_count=page_count,
        extraction_status=extraction_status,
        user_id=user_id
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    # Store chunks + embeddings in ChromaDB using the real document ID
    if extraction_status == "TEXT_EXTRACTED" and text_file_path:
      store_result = store_document_chunks(
        document_id=document.id,
        filename=original_filename,
        user_id=user_id,
        chunks=chunks,
        embeddings=embeddings,
      )

      print(f"Stored {store_result['chunk_count']} chunk(s) in ChromaDB")
      
    return document