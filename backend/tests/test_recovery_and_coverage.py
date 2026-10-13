import io
import pytest
from unittest.mock import patch, MagicMock
from app.models.legal_source import LegalKnowledgeSource
from app.models.legal_repository import LegalRepository
from app.models.legal_coverage import LegalCoverageRequirement
from app.models.maintenance_log import MaintenanceJobLog
from app.services.legal_recovery_service import (
    extract_legal_identity,
    recover_from_alternative_official_source,
    safe_fetch_bytes,
)
from app.services.legal_coverage_service import sync_and_get_coverage_catalogue
from app.services.maintenance_service import execute_maintenance_cycle


def create_sample_pdf_bytes():
    return b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n2 0 obj\n<<\n/Type /Pages\n/Kids [3 0 R]\n/Count 1\n>>\nendobj\n3 0 obj\n<<\n/Type /Page\n/Parent 2 0 R\n/MediaBox [0 0 612 792]\n/Contents 4 0 R\n>>\nendobj\n4 0 obj\n<<\n/Length 44\n>>\nstream\nBT\n/F1 12 Tf\n72 712 Td\n(Legal Document) Tj\nET\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000214 00000 n \ntrailer\n<<\n/Size 5\n/Root 1 0 R\n>>\nstartxref\n308\n%%EOF\n"


@pytest.fixture
def admin_headers(admin_user):
    from app.auth.jwt_handler import create_access_token
    token = create_access_token(data={"sub": admin_user.email})
    return {"Authorization": f"Bearer {token}"}


def test_extract_legal_identity():
    ident = extract_legal_identity(
        title="Maharashtra Shops and Establishments (Regulation of Employment and Conditions of Service) Act, 2017",
        jurisdiction="State - Maharashtra",
        document_type="Act",
    )
    assert "shops" in ident.keywords
    assert "establishments" in ident.keywords
    assert ident.year == 2017
    assert ident.region_state == "Maharashtra"


def test_alternative_source_recovery_from_bundled_offline(db):
    res = recover_from_alternative_official_source(
        title="The Code on Wages, 2019",
        jurisdiction="Central",
        document_type="Act",
        failed_url="https://invalid.gov.in/missing_wages.pdf",
        db=db,
    )
    assert res.success is True
    assert res.content_bytes is not None
    assert res.content_bytes.startswith(b"%PDF-")
    assert "Code on Wages" in res.provenance_notes or "bundled" in res.candidate_url.lower()


def test_alternative_source_recovery_not_found(db):
    res = recover_from_alternative_official_source(
        title="Nonexistent Fabricated Instrument 2099",
        jurisdiction="Antarctica",
        document_type="Act",
        failed_url="https://invalid.gov.in/404.pdf",
        db=db,
    )
    assert res.success is False
    assert "No verified alternative" in res.failure_reason


def test_manual_upload_valid_pdf(client, admin_headers, db):
    pdf_bytes = create_sample_pdf_bytes()
    data = {
        "document_title": "Manual Test Delhi Notification 2026",
        "authority": "Labour Commissioner Delhi",
        "jurisdiction": "State - Delhi",
        "document_type": "Notification",
        "upload_reason": "Government portal 404, manual upload from official office copy",
    }
    files = {
        "file": ("delhi_notification.pdf", io.BytesIO(pdf_bytes), "application/pdf")
    }

    with patch("app.services.pdf_extractor.extract_text_from_pdf") as mock_extract:
        mock_extract.return_value = (
            "extracted/labour_laws/test_manual.txt",
            3,
            "TEXT_EXTRACTED",
            0,
            0,
            3,
        )
        response = client.post(
            "/admin/knowledge-base/sources/upload",
            data=data,
            files=files,
            headers=admin_headers,
        )

    assert response.status_code == 200
    res_data = response.json()
    assert res_data["document_title"] == "Manual Test Delhi Notification 2026"
    assert res_data["source_type"] == "MANUAL_UPLOAD"
    assert res_data["legal_review_status"] == "PENDING_REVIEW"
    assert res_data["indexing_status"] == "NOT_INDEXED"
    assert res_data["is_active"] is False


def test_manual_upload_rejects_non_pdf(client, admin_headers):
    files = {
        "file": ("notes.txt", io.BytesIO(b"Plain text content"), "text/plain")
    }
    data = {
        "document_title": "Invalid File Test",
        "jurisdiction": "Central",
        "document_type": "Act",
    }
    response = client.post(
        "/admin/knowledge-base/sources/upload",
        data=data,
        files=files,
        headers=admin_headers,
    )
    assert response.status_code == 400
    assert "Only PDF files" in response.json()["detail"]


def test_manual_upload_rejects_html_disguised_as_pdf(client, admin_headers):
    files = {
        "file": ("fake.pdf", io.BytesIO(b"<!DOCTYPE html><html><body>Error 404</body></html>"), "application/pdf")
    }
    data = {
        "document_title": "Fake PDF Test",
        "jurisdiction": "Central",
        "document_type": "Act",
    }
    response = client.post(
        "/admin/knowledge-base/sources/upload",
        data=data,
        files=files,
        headers=admin_headers,
    )
    assert response.status_code == 400
    assert "Invalid PDF" in response.json()["detail"]


def test_manual_upload_unauthorized(client):
    files = {
        "file": ("doc.pdf", io.BytesIO(create_sample_pdf_bytes()), "application/pdf")
    }
    data = {
        "document_title": "Unauthorized Test",
        "jurisdiction": "Central",
        "document_type": "Act",
    }
    response = client.post("/admin/knowledge-base/sources/upload", data=data, files=files)
    assert response.status_code in (401, 403)


def test_coverage_catalogue_endpoint(client, admin_headers, db):
    # Add a coverage requirement to test
    req = LegalCoverageRequirement(
        compliance_topic="Wages & Remuneration",
        title="Test Minimum Wages Act",
        instrument_type="Act",
        jurisdiction="Central",
        issuing_authority="Parliament of India",
        is_mandatory=True,
        status="REQUIRED_MISSING",
    )
    db.add(req)
    db.commit()

    response = client.get("/admin/knowledge-base/coverage", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert "total_requirements" in data
    assert "coverage_percentage" in data
    assert "topics" in data
    assert "Wages & Remuneration" in data["topics"]


def test_maintenance_cycle_trigger(client, admin_headers, db):
    with patch("app.services.legal_review_service.reconcile_vector_index") as mock_reconcile:
        mock_reconcile.return_value = {
            "status": "SUCCESS",
            "active_sources_count": 0,
            "verified_active": 0,
            "failed_indexing_count": 0,
            "reconciled_inconsistencies": 0,
            "inconsistencies": [],
        }
        response = client.post("/admin/knowledge-base/maintenance/run", headers=admin_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert "job_id" in data
