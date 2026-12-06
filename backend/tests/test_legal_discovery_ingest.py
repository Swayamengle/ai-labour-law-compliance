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
        source_verification_status="OFFICIAL_DOMAIN",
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


# -----------------------------------------------------------------------------
# Phase 1A Regression Tests: Error Classification, Approval Safety & Versioning
# -----------------------------------------------------------------------------

def test_ssl_error_not_misclassified_as_http_server_error(db):
    """Ensure SSL errors containing '50' or TLS failures are never misclassified as HTTP_SERVER_ERROR."""
    import ssl
    from app.services.legal_discovery_service import _classify_download_exception

    ssl_err = ssl.SSLCertVerificationError(1, "[SSL: CERTIFICATE_VERIFY_FAILED] port 50443")
    code, cat, _ = _classify_download_exception(ssl_err)
    assert code is None
    assert cat == "SSL_CERTIFICATE_ERROR"


def test_http_status_classification():
    from app.services.legal_recovery_service import classify_http_status
    assert classify_http_status(403) == "HTTP_403_FORBIDDEN"
    assert classify_http_status(404) == "HTTP_404_NOT_FOUND"
    assert classify_http_status(429) == "HTTP_429_TOO_MANY_REQUESTS"
    assert classify_http_status(502) == "HTTP_SERVER_ERROR"
    assert classify_http_status(503) == "HTTP_SERVER_ERROR"


def test_failed_downloads_excluded_from_pending_review_queue(client, admin_headers, db):
    """DOWNLOAD_FAILED records must not appear in the PENDING_REVIEW review-ready queue."""
    failed = LegalKnowledgeSource(
        source_url="https://labour.karnataka.gov.in/broken.pdf",
        source_name="Karnataka Labour Department",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Broken Karnataka Notification",
        jurisdiction="State - Karnataka",
        document_type="Notification",
        content_hash="FAILED",
        processing_status="DOWNLOAD_FAILED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        is_active=False,
    )
    ready = LegalKnowledgeSource(
        source_url="https://labour.gov.in/valid.pdf",
        source_name="MoLE",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Valid Central Rules",
        jurisdiction="Central",
        document_type="Rules",
        content_hash="valid_hash_999",
        processing_status="EXTRACTED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        is_active=False,
    )
    db.add_all([failed, ready])
    db.commit()

    resp = client.get("/admin/knowledge-base/sources?legal_review_status=PENDING_REVIEW", headers=admin_headers)
    assert resp.status_code == 200
    titles = [item["document_title"] for item in resp.json()]
    assert "Valid Central Rules" in titles
    assert "Broken Karnataka Notification" not in titles


def test_approval_rejects_failed_draft_unverified_and_state_docs(db, admin_user, tmp_path):
    """approve_legal_source must reject DOWNLOAD_FAILED, Draft, UNVERIFIED, and State-specific docs."""
    txt = tmp_path / "sample.txt"
    txt.write_text("Sample legal text.")

    cases = [
        dict(title="Failed Doc", proc="DOWNLOAD_FAILED", dtype="Act", juris="Central", ver="OFFICIAL_DOMAIN"),
        dict(title="Draft Rules", proc="EXTRACTED", dtype="Draft", juris="Central", ver="OFFICIAL_DOMAIN"),
        dict(title="Unverified Act", proc="EXTRACTED", dtype="Act", juris="Central", ver="UNVERIFIED"),
        dict(title="Maharashtra Act", proc="EXTRACTED", dtype="Act", juris="State - Maharashtra", ver="OFFICIAL_DOMAIN"),
    ]
    for idx, c in enumerate(cases):
        src = LegalKnowledgeSource(
            source_url=f"https://labour.gov.in/case_{idx}.pdf",
            source_name="Test",
            source_verification_status=c["ver"],
            document_title=c["title"],
            jurisdiction=c["juris"],
            document_type=c["dtype"],
            content_hash=f"hash_{idx}",
            extracted_text_path=str(txt),
            processing_status=c["proc"],
            legal_review_status="PENDING_REVIEW",
            indexing_status="NOT_INDEXED",
            is_active=False,
        )
        db.add(src)
        db.commit()
        with pytest.raises(ValueError):
            approve_legal_source(db=db, source_id=src.id, admin_user=admin_user)


def test_previous_version_preserved_when_new_version_indexing_fails(db, admin_user, tmp_path):
    """If indexing v2 fails in store_document_chunks, v1 chunks must NOT be deleted."""
    txt = tmp_path / "v2.txt"
    txt.write_text("Updated Act v2 text.")

    v1 = LegalKnowledgeSource(
        source_url="https://indiacode.nic.in/act_v.pdf",
        source_name="India Code",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Versioned Central Act",
        jurisdiction="Central",
        document_type="Act",
        content_hash="hash_v1",
        version=1,
        chroma_doc_id=9111111,
        processing_status="INDEXED",
        legal_review_status="APPROVED",
        indexing_status="INDEXED",
        is_active=True,
    )
    db.add(v1)
    db.commit()

    v2 = LegalKnowledgeSource(
        source_url="https://indiacode.nic.in/act_v.pdf",
        source_name="India Code",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Versioned Central Act",
        jurisdiction="Central",
        document_type="Act",
        content_hash="hash_v2",
        extracted_text_path=str(txt),
        version=2,
        previous_version_id=v1.id,
        processing_status="EXTRACTED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        is_active=False,
    )
    db.add(v2)
    db.commit()

    with patch("app.services.legal_review_service.chunk_document", return_value=["chunk1"]), \
         patch("app.services.legal_review_service.generate_embeddings", return_value=[[0.1] * 384]), \
         patch("app.services.legal_review_service.store_document_chunks", side_effect=RuntimeError("Chroma write failed")), \
         patch("app.services.legal_review_service.delete_document_chunks") as mock_del:
        res = approve_legal_source(db=db, source_id=v2.id, admin_user=admin_user)

    assert res["indexing_status"] == "INDEX_FAILED"
    mock_del.assert_not_called()
    db.refresh(v1)
    assert v1.is_active is True
    assert v1.indexing_status == "INDEXED"


# -----------------------------------------------------------------------------
# Phase 1B Regression Tests: Cross-URL Dedup, Identity & Approval Idempotency
# -----------------------------------------------------------------------------

def test_cross_url_duplicate_detection_skips_and_preserves_provenance(db, tmp_path):
    """Scenario B: Different URL returning identical SHA-256 skips duplicate creation and records alt URL."""
    pdf_bytes = create_dummy_pdf_bytes("Central Rules identical binary")
    mock_dl = MagicMock(return_value=pdf_bytes)

    seed1 = {
        "url": "https://www.labour.gov.in/static/uploads/2026/05/rules_a.pdf",
        "title": "Code on Wages (Central) Rules, 2026",
        "document_type": "Rules",
        "jurisdiction": "Central",
    }
    seed2 = {
        "url": "https://www.indiacode.nic.in/bitstream/123456789/99999/1/rules_mirror.pdf",
        "title": "Code on Wages (Central) Rules, 2026",
        "document_type": "Rules",
        "jurisdiction": "Central",
    }
    source_info = {"name": "MoLE", "jurisdiction": "Central"}

    with patch("app.services.legal_discovery_service.extract_text_from_pdf") as mock_extract:
        mock_extract.return_value = (str(tmp_path / "rules.txt"), 10, "TEXT_EXTRACTED", 10, 0, 0.2)
        res1 = process_seed_document(seed1, source_info, db, download_fn=mock_dl)
        res2 = process_seed_document(seed2, source_info, db, download_fn=mock_dl)

    assert res1["status"] == "NEW"
    assert res2["status"] == "SKIPPED"
    assert "Cross-URL duplicate" in res2["reason"]
    assert db.query(LegalKnowledgeSource).count() == 1
    row = db.query(LegalKnowledgeSource).first()
    assert row.alternative_source_url == seed2["url"]


def test_cross_url_conflicting_metadata_flagged_and_blocked(db, admin_user, tmp_path):
    """Scenario E: Matching SHA-256 with conflicting jurisdiction flags METADATA_CONFLICT and blocks approval."""
    pdf_bytes = create_dummy_pdf_bytes("Conflicting jurisdiction binary")
    mock_dl = MagicMock(return_value=pdf_bytes)

    seed1 = {
        "url": "https://www.labour.gov.in/static/uploads/2026/05/central.pdf",
        "title": "Central Act",
        "document_type": "Act",
        "jurisdiction": "Central",
    }
    seed2 = {
        "url": "https://mahakamgar.maharashtra.gov.in/state.pdf",
        "title": "State Act",
        "document_type": "Act",
        "jurisdiction": "State - Maharashtra",
    }
    with patch("app.services.legal_discovery_service.extract_text_from_pdf") as mock_extract:
        txt = tmp_path / "doc.txt"
        txt.write_text("Legal text content.")
        mock_extract.return_value = (str(txt), 5, "TEXT_EXTRACTED", 5, 0, 0.1)
        res1 = process_seed_document(seed1, {"name": "MoLE", "jurisdiction": "Central"}, db, download_fn=mock_dl)
        res2 = process_seed_document(seed2, {"name": "MH", "jurisdiction": "State - Maharashtra"}, db, download_fn=mock_dl)

    assert res1["status"] == "NEW"
    assert res2["status"] == "NEW"
    row2 = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == res2["document_id"]).first()
    assert row2.source_verification_status == "METADATA_CONFLICT"
    with pytest.raises(ValueError):
        approve_legal_source(db=db, source_id=row2.id, admin_user=admin_user)


def test_duplicate_approval_is_idempotent(db, admin_user, tmp_path):
    """Calling approve_legal_source twice on an already active/indexed doc must not re-index."""
    txt = tmp_path / "idempotent.txt"
    txt.write_text("Section 1: Wages Act.")
    src = LegalKnowledgeSource(
        source_url="https://www.labour.gov.in/static/uploads/2025/06/wages.pdf",
        source_name="MoLE",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Code on Wages, 2019",
        jurisdiction="Central",
        document_type="Act",
        content_hash="idempotent_hash",
        extracted_text_path=str(txt),
        processing_status="EXTRACTED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        is_active=False,
    )
    db.add(src)
    db.commit()

    with patch("app.services.legal_review_service.chunk_document", return_value=["Chunk 1"]), \
         patch("app.services.legal_review_service.generate_embeddings", return_value=[[0.1] * 384]), \
         patch("app.services.legal_review_service.store_document_chunks") as mock_store:
        r1 = approve_legal_source(db=db, source_id=src.id, admin_user=admin_user)
        r2 = approve_legal_source(db=db, source_id=src.id, admin_user=admin_user)

    assert r1["is_active"] is True
    assert r2["is_active"] is True
    mock_store.assert_called_once()


def test_disabled_unverified_seeds_skipped_by_discovery(db):
    """Disabled/unverified speculative seeds must not be retried by run_legal_discovery."""
    from app.models.legal_repository import LegalRepository

    repo = LegalRepository(
        repo_key="egazette_india",
        name="e-Gazette of India",
        base_url="https://egazette.gov.in",
        organization="GoI",
        jurisdiction="Central",
        source_category="Gazette",
        is_enabled=True,
        is_archived=False,
    )
    db.add(repo)
    db.commit()

    called_urls = []

    def fake_dl(url):
        called_urls.append(url)
        raise ConnectionError("Simulated offline")

    with patch("app.services.legal_discovery_service.sync_bundled_registry_into_db", return_value=0), \
         patch("app.services.legal_recovery_service.recover_from_alternative_official_source") as mock_rec:
        mock_rec.return_value = MagicMock(success=False, content_bytes=None)
        run_legal_discovery(db=db, source_ids=["egazette_india"], download_fn=fake_dl)

    assert "https://egazette.gov.in/WriteReadData/2026/246102.pdf" not in called_urls
    assert "https://egazette.gov.in/WriteReadData/2025/267883.pdf" in called_urls


# -----------------------------------------------------------------------------
# Phase 1C Regression Tests: Disabled Seed Sync, Stale URL Repair & Chroma Check
# -----------------------------------------------------------------------------

def test_sync_disabled_seeds_marks_records_and_prevents_maintenance_retry(db):
    """Disabled speculative seeds must be marked AUTOMATIC_RETRIEVAL_DISABLED and skipped by maintenance."""
    from app.services.legal_discovery_service import sync_disabled_seeds_into_db
    from app.services.maintenance_service import execute_maintenance_cycle

    rec = LegalKnowledgeSource(
        source_url="https://labour.gov.in/sites/default/files/draft_guidelines_work_from_home_2026.pdf",
        source_name="Ministry of Labour & Employment",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Draft Guidelines on Remote Work and Working Hours in IT & Service Establishments",
        jurisdiction="Central",
        document_type="Draft",
        content_hash="FAILED",
        processing_status="DOWNLOAD_FAILED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        failure_category="HTTP_404_NOT_FOUND",
        is_active=False,
    )
    db.add(rec)
    db.commit()

    updated = sync_disabled_seeds_into_db(db)
    assert updated == 1
    db.refresh(rec)
    assert rec.failure_category == "AUTOMATIC_RETRIEVAL_DISABLED"
    assert rec.source_verification_status == "UNVERIFIED_SEED"

    with patch("app.services.maintenance_service.process_seed_document") as mock_proc, \
         patch("app.services.maintenance_service.reconcile_vector_index", return_value={"status": "SUCCESS"}), \
         patch("app.services.maintenance_service.sync_and_get_coverage_catalogue", return_value={"coverage_percentage": 0.0}):
        res = execute_maintenance_cycle(db=db, triggered_by="Test")

    mock_proc.assert_not_called()
    assert res["items_checked"] == 0


def test_retry_download_uses_verified_replacement_url_and_blocks_disabled(client, admin_headers, db, tmp_path):
    """Retry endpoint blocks disabled seeds (400) and upgrades stale URLs to verified config URLs."""
    disabled_rec = LegalKnowledgeSource(
        source_url="https://egazette.gov.in/WriteReadData/2026/246102.pdf",
        source_name="e-Gazette of India",
        source_verification_status="UNVERIFIED_SEED",
        document_title="Notification S.O. 1290(E) - Specification of Minimum Overtime Rates for Factory Workers",
        jurisdiction="Central",
        document_type="Notification",
        content_hash="FAILED",
        processing_status="DOWNLOAD_FAILED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        failure_category="AUTOMATIC_RETRIEVAL_DISABLED",
        is_active=False,
    )
    stale_rec = LegalKnowledgeSource(
        source_url="https://labour.gov.in/sites/default/files/code_on_wages_central_rules_2026.pdf",
        source_name="Ministry of Labour & Employment",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Code on Wages (Central) Rules, 2026",
        jurisdiction="Central",
        document_type="Rules",
        content_hash="FAILED",
        processing_status="DOWNLOAD_FAILED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        is_active=False,
    )
    db.add_all([disabled_rec, stale_rec])
    db.commit()

    r_disabled = client.post(f"/admin/knowledge-base/sources/{disabled_rec.id}/retry-download", headers=admin_headers)
    assert r_disabled.status_code == 400

    with patch("app.api.admin_kb.ingest_single_official_document") as mock_ingest:
        mock_ingest.return_value = {"status": "NEW"}
        r_stale = client.post(f"/admin/knowledge-base/sources/{stale_rec.id}/retry-download", headers=admin_headers)

    assert r_stale.status_code == 200
    called_url = mock_ingest.call_args.kwargs["url"]
    assert called_url == "https://www.labour.gov.in/static/uploads/2026/05/6eb0c35ba63b776487a025e5123b6b12.pdf"


def test_partial_vector_storage_aborts_activation_and_preserves_previous_version(db, admin_user, tmp_path):
    """If store_document_chunks reports fewer stored chunks/IDs than generated, abort activation and keep v1."""
    txt = tmp_path / "partial.txt"
    txt.write_text("Updated Act v2 text.")

    v1 = LegalKnowledgeSource(
        source_url="https://www.labour.gov.in/static/uploads/2025/06/act.pdf",
        source_name="MoLE",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Test Act",
        jurisdiction="Central",
        document_type="Act",
        content_hash="v1_hash",
        version=1,
        chroma_doc_id=9222222,
        processing_status="INDEXED",
        legal_review_status="APPROVED",
        indexing_status="INDEXED",
        is_active=True,
    )
    db.add(v1)
    db.commit()

    v2 = LegalKnowledgeSource(
        source_url="https://www.labour.gov.in/static/uploads/2025/06/act.pdf",
        source_name="MoLE",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Test Act",
        jurisdiction="Central",
        document_type="Act",
        content_hash="v2_hash",
        extracted_text_path=str(txt),
        version=2,
        previous_version_id=v1.id,
        processing_status="EXTRACTED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        is_active=False,
    )
    db.add(v2)
    db.commit()

    with patch("app.services.legal_review_service.chunk_document", return_value=["c1", "c2", "c3"]), \
         patch("app.services.legal_review_service.generate_embeddings", return_value=[[0.1]*384]*3), \
         patch("app.services.legal_review_service.store_document_chunks", return_value={"document_id": 9222223, "chunk_count": 1, "ids": ["x"]}), \
         patch("app.services.legal_review_service.delete_document_chunks") as mock_del:
        res = approve_legal_source(db=db, source_id=v2.id, admin_user=admin_user)

    assert res["indexing_status"] == "INDEX_FAILED"
    assert res["is_active"] is False
    mock_del.assert_not_called()
    db.refresh(v1)
    assert v1.is_active is True
