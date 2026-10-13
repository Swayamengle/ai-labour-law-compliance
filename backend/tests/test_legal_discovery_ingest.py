import io
import pytest
from unittest.mock import patch, MagicMock
from fastapi import status
from pathlib import Path

from app.models.legal_source import LegalKnowledgeSource
from app.models.user import User
from app.auth.hashing import hash_password
from app.auth.jwt_handler import create_access_token
from app.services.legal_sources_config import list_approved_sources, APPROVED_OFFICIAL_SOURCES
from app.services.legal_discovery_service import (
    classify_document_type,
    process_seed_document,
    run_legal_discovery,
    compute_sha256,
)
from app.services.legal_review_service import (
    approve_legal_source,
    reject_legal_source,
    delete_legal_source,
)


@pytest.fixture
def normal_user(db):
    user = User(
        full_name="Standard Employee",
        username="standard_emp",
        email="employee@example.com",
        role="employee",
        hashed_password=hash_password("password123"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_headers(admin_user):
    token = create_access_token(data={"sub": admin_user.email})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def normal_user_headers(normal_user):
    token = create_access_token(data={"sub": normal_user.email})
    return {"Authorization": f"Bearer {token}"}


def create_dummy_pdf_bytes(text_content: str = "Indian Labour Law Document Sample Text") -> bytes:
    """Create minimal valid PDF in memory for tests without external network or heavy dependencies."""
    header = b"%PDF-1.4\n"
    body = f"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /Contents 4 0 R >>\nendobj\n4 0 obj\n<< /Length {len(text_content)} >>\nstream\n{text_content}\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000010 00000 n \n0000000060 00000 n \n0000000120 00000 n \n0000000180 00000 n \ntrailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n300\n%%EOF\n".encode("utf-8")
    return header + body


# -----------------------------------------------------------------------------
# 1. Official Sources Configuration Tests
# -----------------------------------------------------------------------------

def test_approved_official_sources_catalog():
    """Verify that required official Indian sources are defined with expected metadata."""
    sources = list_approved_sources()
    source_ids = [s["id"] for s in sources]

    assert "india_code" in source_ids
    assert "mole_central" in source_ids
    assert "egazette_india" in source_ids
    assert "state_delhi" in source_ids
    assert "state_maharashtra" in source_ids
    assert "state_karnataka" in source_ids

    for s in sources:
        assert s["name"]
        assert s["authority"]
        assert s["base_url"].startswith("https://")
        assert s["jurisdiction"]
        assert s["seed_count"] > 0


def test_classify_document_type():
    """Verify statutory document type detection."""
    assert classify_document_type("Draft Code on Wages Central Rules") == "Draft"
    assert classify_document_type("Industrial Relations Amendment Act, 2026") == "Amendment"
    assert classify_document_type("Notification S.O. 1290(E) Regarding Overtime") == "Notification"
    assert classify_document_type("The Code on Social Security, 2020") == "Act"
    assert classify_document_type("Central Rules on Working Conditions") == "Rules"
    assert classify_document_type("Consolidated Payment of Gratuity Act") == "Consolidated Legislation"


# -----------------------------------------------------------------------------
# 2. Authorization Tests
# -----------------------------------------------------------------------------

def test_authorization_non_admin_forbidden(client, normal_user_headers):
    """Ensure non-admin users cannot trigger discovery or inspect admin knowledge base."""
    resp = client.get("/admin/knowledge-base/official-sources", headers=normal_user_headers)
    assert resp.status_code == status.HTTP_403_FORBIDDEN

    resp = client.post("/admin/knowledge-base/discover", headers=normal_user_headers)
    assert resp.status_code == status.HTTP_403_FORBIDDEN

    resp = client.get("/admin/knowledge-base/sources", headers=normal_user_headers)
    assert resp.status_code == status.HTTP_403_FORBIDDEN


def test_authorization_admin_allowed(client, admin_headers):
    """Ensure admin users can access knowledge base management routes."""
    resp = client.get("/admin/knowledge-base/official-sources", headers=admin_headers)
    assert resp.status_code == status.HTTP_200_OK
    assert isinstance(resp.json(), list)


# -----------------------------------------------------------------------------
# 3. Discovery, Duplicate Detection & Version Change Preservation
# -----------------------------------------------------------------------------

def test_discovery_new_document(db, tmp_path):
    """Test initial discovery and ingestion of a new official document."""
    pdf_bytes = create_dummy_pdf_bytes("Code on Wages 2019 provisions on overtime")
    mock_downloader = MagicMock(return_value=pdf_bytes)

    seed = {
        "url": "https://www.indiacode.nic.in/mock/act_29_2019.pdf",
        "title": "The Code on Wages, 2019",
        "document_type": "Act",
        "jurisdiction": "Central",
        "publication_date": "2019-08-08",
        "effective_date": "2019-08-08",
    }
    source_info = {"name": "India Code", "jurisdiction": "Central"}

    # Mock extract_text_from_pdf to avoid heavy OCR/PDF binaries in unit test
    with patch("app.services.legal_discovery_service.extract_text_from_pdf") as mock_extract:
        mock_extract.return_value = (
            str(tmp_path / "extracted.txt"),
            10,
            "TEXT_EXTRACTED",
            10,
            0,
            0.5,
        )
        res = process_seed_document(seed, source_info, db, download_fn=mock_downloader)

    assert res["status"] == "NEW"
    assert res["version"] == 1
    assert res["legal_review_status"] == "PENDING_REVIEW"  # MUST be pending review

    # Verify database state
    record = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == res["document_id"]).first()
    assert record is not None
    assert record.document_title == "The Code on Wages, 2019"
    assert record.content_hash == compute_sha256(pdf_bytes)
    assert record.version == 1
    assert record.previous_version_id is None
    assert record.legal_review_status == "PENDING_REVIEW"
    assert record.is_active is False


def test_discovery_duplicate_unchanged_skipped(db, tmp_path):
    """Test that unchanged documents are skipped and not reprocessed."""
    pdf_bytes = create_dummy_pdf_bytes("Original content")
    mock_downloader = MagicMock(return_value=pdf_bytes)

    seed = {
        "url": "https://labour.gov.in/mock/rules_2026.pdf",
        "title": "Industrial Relations Central Rules, 2026",
        "document_type": "Rules",
        "jurisdiction": "Central",
    }
    source_info = {"name": "Ministry of Labour & Employment", "jurisdiction": "Central"}

    with patch("app.services.legal_discovery_service.extract_text_from_pdf") as mock_extract:
        mock_extract.return_value = (str(tmp_path / "extracted.txt"), 5, "TEXT_EXTRACTED", 5, 0, 0.2)
        # First discovery
        res1 = process_seed_document(seed, source_info, db, download_fn=mock_downloader)
        assert res1["status"] == "NEW"

        # Second discovery with identical content
        res2 = process_seed_document(seed, source_info, db, download_fn=mock_downloader)
        assert res2["status"] == "SKIPPED"
        assert res2["reason"] == "Content unchanged"

    # Only 1 record should exist in the database
    count = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.source_url == seed["url"]).count()
    assert count == 1


def test_discovery_changed_document_versioning(db, tmp_path):
    """Test that when official document content changes, previous version is preserved and new version is created."""
    pdf_v1 = create_dummy_pdf_bytes("Version 1 content of Draft Notification")
    pdf_v2 = create_dummy_pdf_bytes("Version 2 updated content of Notification with revised wage limits")

    seed = {
        "url": "https://egazette.gov.in/mock/notification_gazette.pdf",
        "title": "Notification on Minimum Wages",
        "document_type": "Notification",
        "jurisdiction": "Central",
    }
    source_info = {"name": "e-Gazette of India", "jurisdiction": "Central"}

    with patch("app.services.legal_discovery_service.extract_text_from_pdf") as mock_extract:
        mock_extract.return_value = (str(tmp_path / "extracted.txt"), 2, "TEXT_EXTRACTED", 2, 0, 0.1)

        # 1. Ingest v1
        mock_downloader_v1 = MagicMock(return_value=pdf_v1)
        res_v1 = process_seed_document(seed, source_info, db, download_fn=mock_downloader_v1)
        assert res_v1["status"] == "NEW"
        doc_v1_id = res_v1["document_id"]

        # 2. Ingest v2 (same URL, changed content bytes)
        mock_downloader_v2 = MagicMock(return_value=pdf_v2)
        res_v2 = process_seed_document(seed, source_info, db, download_fn=mock_downloader_v2)
        assert res_v2["status"] == "UPDATED"
        assert res_v2["version"] == 2
        assert res_v2["previous_version_id"] == doc_v1_id
        assert res_v2["legal_review_status"] == "PENDING_REVIEW"

    # Verify both versions exist in database
    records = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.source_url == seed["url"]).order_by(LegalKnowledgeSource.version).all()
    assert len(records) == 2
    assert records[0].version == 1
    assert records[0].content_hash == compute_sha256(pdf_v1)
    assert records[1].version == 2
    assert records[1].previous_version_id == records[0].id
    assert records[1].content_hash == compute_sha256(pdf_v2)
    assert records[1].legal_review_status == "PENDING_REVIEW"


def test_discovery_download_failure_handling(db):
    """Test that download errors are gracefully handled and marked FAILED without aborting."""
    def failing_downloader(url: str):
        raise ConnectionError("SSL Handshake failed on official server")

    seed = {
        "url": "https://labour.delhi.gov.in/mock/unreachable.pdf",
        "title": "Delhi Minimum Wage Order 2026",
        "document_type": "Notification",
        "jurisdiction": "State - Delhi",
    }
    source_info = {"name": "Delhi Labour Department", "jurisdiction": "State - Delhi"}

    res = process_seed_document(seed, source_info, db, download_fn=failing_downloader)
    assert res["status"] == "FAILED"
    assert "SSL Handshake failed" in res["error"]

    record = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.source_url == seed["url"]).first()
    assert record is not None
    assert record.processing_status in ("DOWNLOAD_FAILED", "FAILED")
    assert "SSL Handshake failed" in record.error_message


# -----------------------------------------------------------------------------
# 4. Legal Review & Approval Workflow Tests
# -----------------------------------------------------------------------------

def test_approve_legal_source_indexing(db, admin_user, tmp_path):
    """Test that approving a pending legal document chunks, embeds, and indexes it into active knowledge base."""
    text_file = tmp_path / "act_text.txt"
    text_file.write_text("Section 1: Short title and commencement. Section 2: Definitions of wages and employee.")

    source = LegalKnowledgeSource(
        source_url="https://www.indiacode.nic.in/mock/test_approval.pdf",
        source_name="India Code",
        document_title="Test Labour Law for Approval",
        jurisdiction="Central",
        document_type="Act",
        content_hash="mock_hash_123456",
        file_path=str(tmp_path / "test.pdf"),
        extracted_text_path=str(text_file),
        version=1,
        processing_status="EXTRACTED",
        legal_review_status="PENDING_REVIEW",
        is_active=False,
        page_count=5,
    )
    db.add(source)
    db.commit()
    db.refresh(source)

    with patch("app.services.legal_review_service.chunk_document") as mock_chunk, \
         patch("app.services.legal_review_service.generate_embeddings") as mock_embed, \
         patch("app.services.legal_review_service.store_document_chunks") as mock_store:

        mock_chunk.return_value = ["Chunk 1 content", "Chunk 2 content"]
        mock_embed.return_value = [[0.1] * 384, [0.2] * 384]

        res = approve_legal_source(db=db, source_id=source.id, admin_user=admin_user)

    assert res["legal_review_status"] == "APPROVED"
    assert res["is_active"] is True
    assert res["chunk_count"] == 2

    # Check database state
    db.refresh(source)
    assert source.legal_review_status == "APPROVED"
    assert source.is_active is True
    assert source.chunk_count == 2
    assert source.reviewed_by_id == admin_user.id
    assert source.reviewed_at is not None

    mock_store.assert_called_once()


def test_reject_legal_source_deactivation(db, admin_user):
    """Test that rejecting a legal document deactivates it and purges chunks from ChromaDB."""
    source = LegalKnowledgeSource(
        source_url="https://www.indiacode.nic.in/mock/test_reject.pdf",
        source_name="India Code",
        document_title="Superseded Notification",
        jurisdiction="Central",
        document_type="Notification",
        content_hash="mock_hash_reject",
        version=1,
        processing_status="INDEXED",
        legal_review_status="APPROVED",
        is_active=True,
        chroma_doc_id=9876543,
        chunk_count=10,
    )
    db.add(source)
    db.commit()
    db.refresh(source)

    with patch("app.services.legal_review_service.delete_document_chunks") as mock_delete_chunks:
        res = reject_legal_source(db=db, source_id=source.id, admin_user=admin_user, reason="Superseded by S.O. 450")

    assert res["legal_review_status"] == "REJECTED"
    assert res["is_active"] is False

    db.refresh(source)
    assert source.legal_review_status == "REJECTED"
    assert source.is_active is False
    assert "Superseded by S.O. 450" in source.error_message

    mock_delete_chunks.assert_called_once_with(document_id=9876543, collection_name="labour_laws")


# -----------------------------------------------------------------------------
# 5. API Endpoints & Filter Queries Tests
# -----------------------------------------------------------------------------

def test_api_sources_filtering(client, admin_headers, db):
    """Test filtering legal sources via API by jurisdiction, document_type, and review_status."""
    src1 = LegalKnowledgeSource(
        source_url="https://example.com/act1",
        source_name="India Code",
        document_title="Central Act 1",
        jurisdiction="Central",
        document_type="Act",
        content_hash="hash1",
        version=1,
        processing_status="EXTRACTED",
        legal_review_status="PENDING_REVIEW",
        is_active=False,
    )
    src2 = LegalKnowledgeSource(
        source_url="https://example.com/delhi_rules",
        source_name="Delhi Labour Dept",
        document_title="Delhi Shops Rules",
        jurisdiction="State - Delhi",
        document_type="Rules",
        content_hash="hash2",
        version=1,
        processing_status="INDEXED",
        legal_review_status="APPROVED",
        is_active=True,
    )
    db.add_all([src1, src2])
    db.commit()

    # Filter by jurisdiction
    resp = client.get("/admin/knowledge-base/sources?jurisdiction=Delhi", headers=admin_headers)
    assert resp.status_code == status.HTTP_200_OK
    items = resp.json()
    assert any(i["document_title"] == "Delhi Shops Rules" for i in items)

    # Filter by legal_review_status
    resp = client.get("/admin/knowledge-base/sources?legal_review_status=PENDING_REVIEW", headers=admin_headers)
    assert resp.status_code == status.HTTP_200_OK
    items = resp.json()
    for item in items:
        assert item["legal_review_status"] == "PENDING_REVIEW"
