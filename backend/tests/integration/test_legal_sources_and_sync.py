"""
test_legal_sources_and_sync.py

Comprehensive tests for:
1. Official Repository Management (CRUD, SSRF & URL validation, enable/disable, archiving).
2. Working Source Links & Secure Stored Document Access (traversal prevention, bundled files).
3. Truthful Index Synchronization (ChromaDB write failures, reconciliation, retry indexing).
"""

import io
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from fastapi import status

from app.models.legal_repository import LegalRepository
from app.models.legal_source import LegalKnowledgeSource
from app.models.user import User
from app.auth.hashing import hash_password
from app.auth.jwt_handler import create_access_token
from app.services.legal_repository_service import LegalRepositoryService
from app.services.legal_discovery_service import is_valid_pdf_payload
from app.services.legal_review_service import (
    approve_legal_source,
    retry_indexing_document,
    reconcile_vector_index,
    reject_legal_source,
)


@pytest.fixture
def normal_user(db):
    user = User(
        full_name="Standard Employee",
        username="emp_test",
        email="emp_test@example.com",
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


def create_dummy_pdf(text_content: str = "Test Labour Law Document") -> bytes:
    header = b"%PDF-1.4\n"
    body = (
        f"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        f"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        f"3 0 obj\n<< /Type /Page /Parent 2 0 R /Contents 4 0 R >>\nendobj\n"
        f"4 0 obj\n<< /Length {len(text_content)} >>\nstream\n{text_content}\nendstream\nendobj\n"
        f"xref\n0 5\n0000000000 65535 f \n0000000010 00000 n \n0000000060 00000 n \n"
        f"0000000120 00000 n \n0000000180 00000 n \ntrailer\n<< /Size 5 /Root 1 0 R >>\n"
        f"startxref\n300\n%%EOF\n"
    ).encode("utf-8")
    return header + body


# =============================================================================
# 1. REPOSITORY MANAGEMENT TESTS (Section 9.1)
# =============================================================================

def test_list_repositories(client, admin_headers, db):
    """Test listing official repositories returns seeded / created records."""
    repo = LegalRepository(
        repo_key="test_repo",
        name="Test Labour Department",
        base_url="https://labour.test.gov.in",
        organization="Govt Test Dept",
        jurisdiction="State",
        jurisdiction_region="Punjab",
        source_category="state_gov",
        is_enabled=True,
        verification_status="UNVERIFIED",
    )
    db.add(repo)
    db.commit()

    resp = client.get("/admin/knowledge-base/repositories", headers=admin_headers)
    assert resp.status_code == status.HTTP_200_OK
    items = resp.json()
    assert any(r["name"] == "Test Labour Department" for r in items)


def test_add_valid_repository(client, admin_headers):
    """Test adding a valid official repository."""
    payload = {
        "name": "Haryana Labour Portal",
        "base_url": "https://hrylabour.gov.in",
        "organization": "Department of Labour, Haryana",
        "jurisdiction": "State",
        "jurisdiction_region": "Haryana",
        "source_category": "state_gov",
        "description": "Official labour portal for Haryana notifications",
        "is_enabled": True,
    }
    resp = client.post("/admin/knowledge-base/repositories", json=payload, headers=admin_headers)
    assert resp.status_code == status.HTTP_201_CREATED
    data = resp.json()
    assert data["name"] == "Haryana Labour Portal"
    assert data["base_url"] == "https://hrylabour.gov.in"
    assert data["verification_status"] in ("OFFICIAL_DOMAIN", "UNVERIFIED", "VERIFIED")


def test_reject_malformed_urls(client, admin_headers):
    """Test rejecting malformed or invalid URLs."""
    payload = {
        "name": "Invalid URL Repo",
        "base_url": "not-a-valid-url",
        "organization": "Invalid",
        "jurisdiction": "Central",
        "source_category": "central_gov",
    }
    resp = client.post("/admin/knowledge-base/repositories", json=payload, headers=admin_headers)
    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY or resp.status_code == status.HTTP_400_BAD_REQUEST


def test_reject_unsupported_url_schemes(client, admin_headers):
    """Test rejecting dangerous or unsupported schemes (file:, javascript:, localhost)."""
    for bad_url in ["file:///etc/passwd", "javascript:alert(1)", "http://127.0.0.1:8000"]:
        payload = {
            "name": f"Bad Scheme {bad_url}",
            "base_url": bad_url,
            "organization": "Test",
            "jurisdiction": "Central",
            "source_category": "central_gov",
        }
        resp = client.post("/admin/knowledge-base/repositories", json=payload, headers=admin_headers)
        assert resp.status_code in (status.HTTP_400_BAD_REQUEST, status.HTTP_422_UNPROCESSABLE_ENTITY)


def test_duplicate_repository_detection(client, admin_headers, db):
    """Test duplicate repository detection by name or normalized URL."""
    payload = {
        "name": "Telangana Labour Department",
        "base_url": "https://labour.telangana.gov.in",
        "organization": "Labour Dept Telangana",
        "jurisdiction": "State",
        "jurisdiction_region": "Telangana",
        "source_category": "state_gov",
    }
    resp1 = client.post("/admin/knowledge-base/repositories", json=payload, headers=admin_headers)
    assert resp1.status_code == status.HTTP_201_CREATED

    # Try creating with same base_url
    resp2 = client.post("/admin/knowledge-base/repositories", json=payload, headers=admin_headers)
    assert resp2.status_code == status.HTTP_400_BAD_REQUEST
    assert "already exists" in resp2.json()["detail"].lower()


def test_edit_repository_metadata(client, admin_headers, db):
    """Test updating repository metadata."""
    repo = LegalRepository(
        repo_key="edit_test_repo",
        name="Original Name",
        base_url="https://original.gov.in",
        organization="Original Org",
        jurisdiction="Central",
        source_category="central_gov",
        is_enabled=True,
    )
    db.add(repo)
    db.commit()

    update_payload = {
        "name": "Updated Org Name",
        "description": "Updated repository description",
    }
    resp = client.put(f"/admin/knowledge-base/repositories/{repo.id}", json=update_payload, headers=admin_headers)
    assert resp.status_code == status.HTTP_200_OK
    assert resp.json()["name"] == "Updated Org Name"
    assert resp.json()["description"] == "Updated repository description"


def test_url_changes_and_verification_reset(client, admin_headers, db):
    """Test that changing URL re-sets verification status to UNVERIFIED."""
    repo = LegalRepository(
        repo_key="url_change_repo",
        name="URL Change Test",
        base_url="https://old.gov.in",
        organization="Org",
        jurisdiction="Central",
        source_category="central_gov",
        verification_status="VERIFIED",
        is_enabled=True,
    )
    db.add(repo)
    db.commit()

    resp = client.put(f"/admin/knowledge-base/repositories/{repo.id}", json={"base_url": "https://new.nic.in"}, headers=admin_headers)
    assert resp.status_code == status.HTTP_200_OK
    assert resp.json()["base_url"] == "https://new.nic.in"
    assert resp.json()["verification_status"] in ("UNVERIFIED", "OFFICIAL_DOMAIN")


def test_disable_and_reenable_repository(client, admin_headers, db):
    """Test disabling excludes from active list; re-enabling restores it."""
    repo = LegalRepository(
        repo_key="toggle_repo",
        name="Toggle Test Repo",
        base_url="https://toggle.gov.in",
        organization="Toggle Dept",
        jurisdiction="Central",
        source_category="central_gov",
        is_enabled=True,
    )
    db.add(repo)
    db.commit()

    # Disable
    resp_off = client.patch(f"/admin/knowledge-base/repositories/{repo.id}/status", json={"is_enabled": False}, headers=admin_headers)
    assert resp_off.status_code == status.HTTP_200_OK
    assert resp_off.json()["is_enabled"] is False

    # Check enabled list in service
    enabled_repos = LegalRepositoryService.get_enabled_repositories(db)
    assert not any(r.id == repo.id for r in enabled_repos)

    # Re-enable
    resp_on = client.patch(f"/admin/knowledge-base/repositories/{repo.id}/status", json={"is_enabled": True}, headers=admin_headers)
    assert resp_on.status_code == status.HTTP_200_OK
    assert resp_on.json()["is_enabled"] is True


def test_archive_repository_preserves_provenance(client, admin_headers, db):
    """Test soft-archiving a repository preserves its document history."""
    repo = LegalRepository(
        repo_key="archive_repo",
        name="Archive Test Repo",
        base_url="https://archive.gov.in",
        organization="Archive Dept",
        jurisdiction="Central",
        source_category="central_gov",
        is_enabled=True,
    )
    db.add(repo)
    db.commit()

    # Associated document
    doc = LegalKnowledgeSource(
        source_url="https://archive.gov.in/doc1.pdf",
        source_name="Archive Test Repo",
        document_title="Historical Notification 2021",
        jurisdiction="Central",
        document_type="Notification",
        content_hash="hash_archived_1",
        repository_id=repo.id,
        processing_status="INDEXED",
        legal_review_status="APPROVED",
        is_active=True,
    )
    db.add(doc)
    db.commit()

    resp = client.delete(f"/admin/knowledge-base/repositories/{repo.id}", headers=admin_headers)
    assert resp.status_code == status.HTTP_200_OK
    assert resp.json()["repository"]["is_archived"] is True
    assert resp.json()["repository"]["is_enabled"] is False

    # Verify document provenance is preserved
    db.refresh(doc)
    assert doc.id is not None
    assert doc.repository_id == repo.id
    assert doc.document_title == "Historical Notification 2021"


def test_unauthorized_user_cannot_manage_repositories(client, normal_user_headers):
    """Ensure non-admin receives 403 Forbidden on repository management."""
    resp = client.post("/admin/knowledge-base/repositories", json={"name": "X", "base_url": "https://x.gov.in", "organization": "X", "jurisdiction": "Central", "source_category": "central_gov"}, headers=normal_user_headers)
    assert resp.status_code == status.HTTP_403_FORBIDDEN


def test_seed_repositories_no_duplicates(db):
    """Test seed function is idempotent and never creates duplicate rows."""
    r1 = LegalRepositoryService.seed_initial_repositories(db)
    count1 = db.query(LegalRepository).count()

    r2 = LegalRepositoryService.seed_initial_repositories(db)
    count2 = db.query(LegalRepository).count()

    assert count1 == count2


# =============================================================================
# 2. SOURCE LINK BEHAVIOR & SECURE STORAGE TESTS (Section 9.2)
# =============================================================================

def test_bundled_document_links_cleaned_and_accessible(client, admin_headers, db, tmp_path):
    """Test bundled document does not expose bundled:// and provides secure view."""
    sample_pdf = tmp_path / "The_Code_on_Wages_2019.pdf"
    sample_pdf.write_bytes(create_dummy_pdf("The Code on Wages, 2019 Official Text"))

    source = LegalKnowledgeSource(
        source_url=None,  # Not a public web link
        source_name="Bundled Central Labour Code",
        document_title="The Code on Wages, 2019",
        source_type="BUNDLED",
        jurisdiction="Central",
        document_type="Act",
        content_hash="bundled_hash_wages",
        file_path=str(sample_pdf),
        version=1,
        processing_status="INDEXED",
        legal_review_status="APPROVED",
        indexing_status="INDEXED",
        is_active=True,
    )
    db.add(source)
    db.commit()
    db.refresh(source)

    # 1. Fetch details: check flags
    resp = client.get(f"/admin/knowledge-base/sources/{source.id}", headers=admin_headers)
    assert resp.status_code == status.HTTP_200_OK
    data = resp.json()["source"]
    assert data["source_type"] == "BUNDLED"
    assert data["source_url"] is None
    assert data["can_view_document"] is True

    # 2. Secure view endpoint
    with patch("app.api.admin_kb.LABOUR_LAW_SOURCE_DIR", tmp_path):
        resp_view = client.get(f"/admin/knowledge-base/documents/{source.id}/view", headers=admin_headers)
        assert resp_view.status_code == status.HTTP_200_OK
        assert resp_view.headers["content-type"] == "application/pdf"
        assert b"%PDF-1.4" in resp_view.content


def test_path_traversal_attempts_rejected(client, admin_headers, db):
    """Test that requesting stored documents outside allowed directories is rejected with 403."""
    bad_source = LegalKnowledgeSource(
        source_url=None,
        source_name="Malicious Path Test",
        document_title="System Password File",
        jurisdiction="Central",
        document_type="Act",
        content_hash="bad_hash",
        file_path="/etc/passwd",
        version=1,
        processing_status="FAILED",
        legal_review_status="PENDING_REVIEW",
    )
    db.add(bad_source)
    db.commit()

    resp = client.get(f"/admin/knowledge-base/documents/{bad_source.id}/view", headers=admin_headers)
    assert resp.status_code in (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND)


def test_missing_stored_file_returns_404(client, admin_headers, db):
    """Test that referencing a non-existent file on disk returns 404."""
    source = LegalKnowledgeSource(
        source_url=None,
        source_name="Missing File Test",
        document_title="Missing Act",
        jurisdiction="Central",
        document_type="Act",
        content_hash="missing_hash",
        file_path="downloads/legal_sources/non_existent_file_999.pdf",
        version=1,
        processing_status="DOWNLOADED",
        legal_review_status="PENDING_REVIEW",
    )
    db.add(source)
    db.commit()

    resp = client.get(f"/admin/knowledge-base/documents/{source.id}/view", headers=admin_headers)
    assert resp.status_code == status.HTTP_404_NOT_FOUND


def test_html_error_page_rejected_as_pdf():
    """Test that HTML 404 or 500 error pages are rejected as invalid PDF downloads."""
    html_page = b"<!DOCTYPE html><html><body><h1>404 Not Found</h1></body></html>"
    is_valid, reason = is_valid_pdf_payload(html_page)
    assert is_valid is False
    assert "HTML" in reason


def test_invalid_and_empty_downloads_fail_safely():
    """Test empty bytes or corrupt payloads fail verification safely."""
    assert is_valid_pdf_payload(b"")[0] is False
    assert is_valid_pdf_payload(b"random text that is not a pdf")[0] is False
    assert is_valid_pdf_payload(create_dummy_pdf())[0] is True


# =============================================================================
# 3. TRUTHFUL INDEX SYNCHRONIZATION TESTS (Section 9.3)
# =============================================================================

def test_successful_indexing_produces_active_record(db, admin_user, tmp_path):
    """Test that successful Chroma write marks document active and indexing_status='INDEXED'."""
    text_file = tmp_path / "valid_act.txt"
    text_file.write_text("Section 1: Payment of Gratuity. Every employee shall receive gratuity.")

    source = LegalKnowledgeSource(
        source_url="https://indiacode.nic.in/mock/gratuity.pdf",
        source_name="India Code",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="The Payment of Gratuity Act",
        jurisdiction="Central",
        document_type="Act",
        content_hash="gratuity_hash_1",
        file_path=str(tmp_path / "gratuity.pdf"),
        extracted_text_path=str(text_file),
        version=1,
        processing_status="EXTRACTED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        is_active=False,
    )
    db.add(source)
    db.commit()

    with patch("app.services.legal_review_service.chunk_document") as mock_chunk, \
         patch("app.services.legal_review_service.generate_embeddings") as mock_embed, \
         patch("app.services.legal_review_service.store_document_chunks") as mock_store, \
         patch("app.services.legal_review_service._save_registry"):

        mock_chunk.return_value = ["Chunk 1", "Chunk 2"]
        mock_embed.return_value = [[0.1] * 384, [0.2] * 384]
        mock_store.return_value = {"document_id": 1234, "chunk_count": 2}

        res = approve_legal_source(db=db, source_id=source.id, admin_user=admin_user)

    assert res["legal_review_status"] == "APPROVED"
    assert res["indexing_status"] == "INDEXED"
    assert res["is_active"] is True

    db.refresh(source)
    assert source.indexing_status == "INDEXED"
    assert source.is_active is True
    assert source.chunk_count == 2


def test_failed_embedding_generation_does_not_produce_active_record(db, admin_user, tmp_path):
    """Test that embedding generation failure sets indexing_status='INDEX_FAILED' and is_active=False."""
    text_file = tmp_path / "fail_embed.txt"
    text_file.write_text("Some text for embedding failure test.")

    source = LegalKnowledgeSource(
        source_url="https://indiacode.nic.in/mock/fail.pdf",
        source_name="India Code",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Failed Embed Act",
        jurisdiction="Central",
        document_type="Act",
        content_hash="embed_fail_hash",
        file_path=str(tmp_path / "fail.pdf"),
        extracted_text_path=str(text_file),
        version=1,
        processing_status="EXTRACTED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        is_active=False,
    )
    db.add(source)
    db.commit()

    with patch("app.services.legal_review_service.chunk_document") as mock_chunk, \
         patch("app.services.legal_review_service.generate_embeddings") as mock_embed:

        mock_chunk.return_value = ["Chunk 1"]
        mock_embed.side_effect = RuntimeError("Embedding model OOM / GPU Error")

        res = approve_legal_source(db=db, source_id=source.id, admin_user=admin_user)

    # Document is legally approved, but technical indexing failed
    assert res["legal_review_status"] == "APPROVED"
    assert res["indexing_status"] == "INDEX_FAILED"
    assert res["is_active"] is False

    db.refresh(source)
    assert source.legal_review_status == "APPROVED"
    assert source.indexing_status == "INDEX_FAILED"
    assert source.is_active is False
    assert "Embedding model OOM" in source.error_message


def test_retry_indexing_for_failed_document(db, admin_user, tmp_path):
    """Test retry_indexing_document successfully re-indexes a failed document."""
    text_file = tmp_path / "retry_act.txt"
    text_file.write_text("Retry act content text.")

    source = LegalKnowledgeSource(
        source_url="https://indiacode.nic.in/mock/retry.pdf",
        source_name="India Code",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="Retry Act",
        jurisdiction="Central",
        document_type="Act",
        content_hash="retry_hash",
        file_path=str(tmp_path / "retry.pdf"),
        extracted_text_path=str(text_file),
        version=1,
        processing_status="EXTRACTED",
        legal_review_status="APPROVED",
        indexing_status="INDEX_FAILED",
        error_message="Previous failure",
        is_active=False,
    )
    db.add(source)
    db.commit()

    with patch("app.services.legal_review_service.chunk_document") as mock_chunk, \
         patch("app.services.legal_review_service.generate_embeddings") as mock_embed, \
         patch("app.services.legal_review_service.store_document_chunks") as mock_store:

        mock_chunk.return_value = ["Chunk A"]
        mock_embed.return_value = [[0.5] * 384]
        mock_store.return_value = {"document_id": 5555, "chunk_count": 1}

        res = retry_indexing_document(db=db, source_id=source.id, admin_user=admin_user)

    assert res["indexing_status"] == "INDEXED"
    assert res["is_active"] is True

    db.refresh(source)
    assert source.indexing_status == "INDEXED"
    assert source.is_active is True
    assert source.error_message is None


def test_missing_vectors_detected_by_reconciliation(db):
    """Test that reconciliation marks active sources whose chunks are missing in Chroma as INDEX_FAILED."""
    source = LegalKnowledgeSource(
        source_url="https://indiacode.nic.in/mock/reconcile.pdf",
        source_name="India Code",
        document_title="Ghost Act in DB",
        jurisdiction="Central",
        document_type="Act",
        content_hash="ghost_hash",
        version=1,
        chroma_doc_id=77777,
        processing_status="INDEXED",
        legal_review_status="APPROVED",
        indexing_status="INDEXED",
        is_active=True,
    )
    db.add(source)
    db.commit()

    # Mock collection.get returning 0 chunks
    mock_coll = MagicMock()
    mock_coll.get.return_value = {"ids": []}

    with patch("app.services.vector_store_service._get_collection", return_value=mock_coll):
        res = reconcile_vector_index(db=db)

    assert res["status"] == "SUCCESS"
    assert res["reconciled_inconsistencies"] >= 1

    db.refresh(source)
    assert source.is_active is False
    assert source.indexing_status == "INDEX_FAILED"
    assert "No chunks found in ChromaDB" in source.error_message


def test_active_vector_index_endpoint_returns_only_active_indexed(client, admin_headers, db):
    """Test that /active-index returns only records where is_active=True and indexing_status='INDEXED'."""
    src_active = LegalKnowledgeSource(
        source_url="https://example.com/act_active.pdf",
        source_name="Test Source",
        document_title="Active Law 1",
        jurisdiction="Central",
        document_type="Act",
        content_hash="h1",
        version=1,
        processing_status="INDEXED",
        legal_review_status="APPROVED",
        indexing_status="INDEXED",
        is_active=True,
        chroma_doc_id=111,
        chunk_count=5,
    )
    src_failed = LegalKnowledgeSource(
        source_url="https://example.com/act_failed.pdf",
        source_name="Test Source",
        document_title="Approved But Failed Index Law",
        jurisdiction="Central",
        document_type="Act",
        content_hash="h2",
        version=1,
        processing_status="EXTRACTED",
        legal_review_status="APPROVED",
        indexing_status="INDEX_FAILED",
        is_active=False,
    )
    db.add_all([src_active, src_failed])
    db.commit()

    resp = client.get("/admin/knowledge-base/active-index", headers=admin_headers)
    assert resp.status_code == status.HTTP_200_OK
    items = resp.json()
    titles = [i["document_title"] for i in items]
    assert "Active Law 1" in titles
    assert "Approved But Failed Index Law" not in titles
