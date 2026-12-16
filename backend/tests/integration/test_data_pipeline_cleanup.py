import io
from pathlib import Path
from unittest.mock import patch

import chromadb
import fitz
from fastapi import BackgroundTasks, UploadFile

from app.core import config as cfg
from app.models.document import Document
from app.services import document_service as doc_service
from app.services import labour_law_ingest_service as ingest_service
from app.services import vector_store_service as vs_service


def _create_pdf(path: Path, text: str) -> Path:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 72), text)
    doc.save(str(path))
    doc.close()
    return path


def _setup_ephemeral_chroma(tmp_path: Path, monkeypatch):
    chroma_dir = tmp_path / "chroma_test"
    client = chromadb.PersistentClient(path=str(chroma_dir))
    monkeypatch.setattr(vs_service, "_client", client)
    monkeypatch.setattr(vs_service, "_collections", {})
    return client


def test_legal_pipeline_auto_deletes_temp_and_dedupes(tmp_path, monkeypatch):
    _setup_ephemeral_chroma(tmp_path, monkeypatch)
    pdf_a = _create_pdf(
        cfg.LEGAL_SOURCES_DIR / "code_wages_test.pdf",
        "Section 15: Permissible deductions from wages under the Code on Wages, 2019.",
    )
    pdf_b = _create_pdf(
        cfg.LEGAL_SOURCES_DIR / "code_wages_duplicate_name.pdf",
        "Section 15: Permissible deductions from wages under the Code on Wages, 2019.",
    )
    # Make pdf_b byte-identical to pdf_a to test cross-filename hash dedupe
    pdf_b.write_bytes(pdf_a.read_bytes())

    with patch("app.services.labour_law_ingest_service.generate_embeddings", side_effect=lambda c: [[0.1] * 16 for _ in c]):
        results = ingest_service.ingest_all_labour_laws()

    statuses = {r["filename"]: r["status"] for r in results}
    assert "NEW" in statuses.values()
    assert "SKIPPED" in statuses.values()

    # Cleaned file exists in LEGAL_CLEANED_DIR; raw temp file in EXTRACTED_TMP_DIR is auto-deleted
    cleaned_files = list(cfg.LEGAL_CLEANED_DIR.glob("*.cleaned.txt"))
    assert len(cleaned_files) == 1
    assert cleaned_files[0].read_text(encoding="utf-8").strip()
    assert list(cfg.EXTRACTED_TMP_DIR.glob("*.txt")) == []

    # Registry has only 1 entry
    registry = ingest_service._load_registry()
    assert len(registry) == 1

    # Retrieval from labour_laws collection works
    hits = vs_service.search_collection_chunks(
        query_embedding=[0.1] * 16,
        collection_name=ingest_service.LABOUR_LAW_COLLECTION_NAME,
        top_k=3,
        similarity_threshold=2.0,
    )
    assert len(hits) >= 1
    assert "deductions" in hits[0]["text"].lower()


def test_user_document_pipeline_auto_delete_dedupe_and_isolation(db, test_user_a, test_user_b, tmp_path, monkeypatch):
    _setup_ephemeral_chroma(tmp_path, monkeypatch)

    # Point SessionLocal in document_service to test sqlite session that won't close prematurely
    class _NoCloseSession:
        def __init__(self, inner):
            self._inner = inner

        def __getattr__(self, item):
            return getattr(self._inner, item)

        def close(self):
            pass

    monkeypatch.setattr("app.database.session.SessionLocal", lambda: _NoCloseSession(db))

    pdf_src = _create_pdf(
        tmp_path / "contract_sample.pdf",
        "Employment Agreement: Employee salary is INR 50000 per month with 30 days notice.",
    )
    pdf_bytes = pdf_src.read_bytes()

    def _run_upload(user, name):
        bg = BackgroundTasks()
        up = UploadFile(filename=name, file=io.BytesIO(pdf_bytes))
        doc = doc_service.save_upload_file(bg, up, db, user.id)
        for task in bg.tasks:
            task.func(*task.args, **task.kwargs)
        db.refresh(doc)
        return doc

    with patch("app.services.document_service.generate_embeddings", side_effect=lambda c: [[0.25] * 16 for _ in c]):
        doc_a1 = _run_upload(test_user_a, "contract_a1.pdf")
        doc_a2 = _run_upload(test_user_a, "contract_a2_same_user.pdf")
        doc_b = _run_upload(test_user_b, "contract_b.pdf")

    # Same user duplicate upload reuses existing Document without duplicating files/chunks
    assert doc_a2.id == doc_a1.id
    # Different user gets isolated Document
    assert doc_b.id != doc_a1.id

    # Cleaned files are in DOCUMENT_CLEANED_DIR, never in LEGAL_CLEANED_DIR
    doc_cleaned = list(cfg.DOCUMENT_CLEANED_DIR.glob("*.cleaned.txt"))
    assert len(doc_cleaned) == 2
    assert list(cfg.LEGAL_CLEANED_DIR.glob("*.cleaned.txt")) == []
    # Raw temp files auto-deleted after success
    assert list(cfg.EXTRACTED_TMP_DIR.glob("*.txt")) == []

    # Account isolation: querying doc_a1 returns only doc_a1 chunks, not doc_b
    hits_a = vs_service.search_similar_chunks([0.25] * 16, [doc_a1.id], top_k=5, similarity_threshold=2.0)
    assert len(hits_a) >= 1
    assert all(h["document_id"] == doc_a1.id for h in hits_a)
    hits_b_as_a = vs_service.search_similar_chunks([0.25] * 16, [doc_b.id], top_k=5, similarity_threshold=2.0)
    assert all(h["document_id"] == doc_b.id for h in hits_b_as_a)


def test_failure_retains_raw_extracted_temp_file(db, test_user_a, tmp_path, monkeypatch):
    _setup_ephemeral_chroma(tmp_path, monkeypatch)

    class _NoCloseSession:
        def __init__(self, inner):
            self._inner = inner

        def __getattr__(self, item):
            return getattr(self._inner, item)

        def close(self):
            pass

    monkeypatch.setattr("app.database.session.SessionLocal", lambda: _NoCloseSession(db))

    pdf_src = _create_pdf(
        tmp_path / "fail_contract.pdf",
        "Employment contract clause for failure-retention test.",
    )
    bg = BackgroundTasks()
    up = UploadFile(filename="fail_contract.pdf", file=io.BytesIO(pdf_src.read_bytes()))
    doc = doc_service.save_upload_file(bg, up, db, test_user_a.id)

    with patch("app.services.document_service.store_document_chunks", side_effect=RuntimeError("Simulated Chroma failure")):
        with patch("app.services.document_service.generate_embeddings", side_effect=lambda c: [[0.3] * 16 for _ in c]):
            for task in bg.tasks:
                task.func(*task.args, **task.kwargs)

    db.refresh(doc)
    assert doc.extraction_status == "FAILED"
    # Raw extracted temp file MUST be retained on failure for retry/debug
    retained = list(cfg.EXTRACTED_TMP_DIR.glob("*.txt"))
    assert len(retained) == 1
