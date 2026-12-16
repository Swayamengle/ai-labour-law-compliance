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
    import fitz
    import app.core.config as cfg

    pdf_path = cfg.LEGAL_SOURCES_DIR / "The Code on Wages, 2019 (No. 29 of 2019).pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (50, 72),
        "The Code on Wages, 2019 (Act No. 29 of 2019). Minimum wages and payment of wages.",
    )
    doc.save(str(pdf_path))
    doc.close()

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
    assert "Code on Wages" in res.provenance_notes or "legal_sources" in res.candidate_url.lower()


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


# -----------------------------------------------------------------------------
# Phase 1A Regression Tests: Downloader Security, HTML Resolution & Coverage
# -----------------------------------------------------------------------------

def test_safe_fetch_rejects_private_ips_and_non_https():
    from app.services.legal_recovery_service import safe_fetch_document

    for bad_url in [
        "http://labour.gov.in/file.pdf",
        "https://127.0.0.1/secret.pdf",
        "https://10.0.0.1/internal.pdf",
        "https://172.16.0.5/internal.pdf",
        "https://192.168.1.1/router.pdf",
        "https://[::1]/loopback.pdf",
        "https://evil.example.com/fake.pdf",
    ]:
        res = safe_fetch_document(bad_url)
        assert res.success is False
        assert res.failure_category in ("UNSUPPORTED_SCHEME", "UNAPPROVED_DOMAIN", "SSRF_BLOCKED")


def test_safe_fetch_blocks_redirect_to_unapproved_or_private_target():
    from unittest.mock import MagicMock
    from app.services.legal_recovery_service import safe_fetch_document

    mock_resp = MagicMock()
    mock_resp.status = 302
    mock_resp.getheader.side_effect = lambda k: "https://127.0.0.1/admin" if k == "Location" else ""

    mock_conn = MagicMock()
    mock_conn.getresponse.return_value = mock_resp

    with patch("app.services.legal_recovery_service._resolve_and_validate_host", return_value=(True, "164.100.1.1", None, None)), \
         patch("app.services.legal_recovery_service._PinnedHTTPSConnection", return_value=mock_conn):
        res = safe_fetch_document("https://labour.gov.in/redirect.pdf")

    assert res.success is False
    assert res.failure_category == "UNAPPROVED_DOMAIN"


def test_safe_fetch_rejects_oversized_download():
    from unittest.mock import MagicMock
    from app.services.legal_recovery_service import safe_fetch_document

    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.getheader.side_effect = lambda k: "999999999" if k == "Content-Length" else "application/pdf"

    mock_conn = MagicMock()
    mock_conn.getresponse.return_value = mock_resp

    with patch("app.services.legal_recovery_service._resolve_and_validate_host", return_value=(True, "164.100.1.1", None, None)), \
         patch("app.services.legal_recovery_service._PinnedHTTPSConnection", return_value=mock_conn):
        res = safe_fetch_document("https://labour.gov.in/huge.pdf", max_bytes=1024)

    assert res.success is False
    assert res.failure_category == "FILE_TOO_LARGE"


def test_html_landing_page_resolves_indiacode_bitstream_and_rejects_unrelated():
    from app.services.legal_recovery_service import FetchResult, resolve_html_landing_page_pdf

    html = b"""
    <html><body>
      <a href="/bitstream/123456789/1487/1/payment_of_gratuity_act_1972.pdf">Payment of Gratuity Act 1972 PDF</a>
      <a href="https://labour.gov.in/unrelated_annual_report_2010.pdf">Annual Report</a>
    </body></html>
    """
    import fitz
    doc = fitz.open()
    p = doc.new_page()
    p.insert_text((72, 72), "THE PAYMENT OF GRATUITY ACT, 1972 ACT NO. 39 OF 1972")
    valid_pdf = doc.tobytes()

    def fake_fetcher(url):
        if "payment_of_gratuity_act_1972.pdf" in url:
            return FetchResult(success=True, content_bytes=valid_pdf, http_status=200, final_url=url)
        return FetchResult(success=False, error_message="Not found", http_status=404)

    res = resolve_html_landing_page_pdf(
        landing_url="https://www.indiacode.nic.in/handle/123456789/1487",
        html_bytes=html,
        title="The Payment of Gratuity Act, 1972 (Act No. 39 of 1972)",
        jurisdiction="Central",
        document_type="Act",
        fetcher=fake_fetcher,
    )
    assert res.success is True
    assert res.content_bytes == valid_pdf
    assert "bitstream" in (res.candidate_url or "")


def test_coverage_does_not_count_download_failed_or_draft_as_covered(db):
    from app.models.legal_coverage import LegalCoverageRequirement
    from app.models.legal_source import LegalKnowledgeSource
    from app.services.legal_coverage_service import sync_and_get_coverage_catalogue

    failed_src = LegalKnowledgeSource(
        source_url="https://indiacode.nic.in/handle/123456789/1487",
        source_name="India Code",
        source_verification_status="OFFICIAL_DOMAIN",
        document_title="The Payment of Gratuity Act, 1972",
        jurisdiction="Central",
        document_type="Act",
        content_hash="FAILED",
        processing_status="DOWNLOAD_FAILED",
        legal_review_status="PENDING_REVIEW",
        indexing_status="NOT_INDEXED",
        is_active=False,
    )
    req = LegalCoverageRequirement(
        compliance_topic="Social Security & Welfare",
        title="The Payment of Gratuity Act, 1972",
        instrument_type="Act",
        jurisdiction="Central",
        issuing_authority="Parliament of India",
        is_mandatory=True,
    )
    db.add_all([failed_src, req])
    db.commit()

    overview = sync_and_get_coverage_catalogue(db)
    assert overview["covered_count"] == 0
    assert overview["download_failed_count"] == 1
    assert overview["topics"]["Social Security & Welfare"][0]["status"] == "DOWNLOAD_FAILED"


def test_pdf_identity_verification_rejects_unrelated_pdf():
    """verify_pdf_document_identity must reject a real PDF whose text belongs to an unrelated Act."""
    import fitz
    from app.services.legal_recovery_service import verify_pdf_document_identity

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "THE CODE ON WAGES, 2019 NO. 29 OF 2019 An Act to amend laws relating to wages.")
    wages_pdf = doc.tobytes()

    ok_match, _ = verify_pdf_document_identity(
        wages_pdf, expected_title="The Code on Wages, 2019 (Act No. 29 of 2019)", expected_doc_type="Act", expected_jurisdiction="Central"
    )
    ok_mismatch, reason = verify_pdf_document_identity(
        wages_pdf, expected_title="Industrial Relations (Central) Rules, 2026", expected_doc_type="Rules", expected_jurisdiction="Central"
    )
    assert ok_match is True
    assert ok_mismatch is False
    assert "mismatch" in reason.lower()


def test_extensionless_pdf_endpoint_detected_as_valid_pdf(db, tmp_path):
    """Valid PDFs served from URLs without .pdf extension (e.g. India Code API bitstreams) must succeed."""
    import fitz
    from app.services.legal_discovery_service import process_seed_document

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "The Code on Social Security, 2020 (ACT NO. 36 OF 2020) IndiaCode")
    ss_pdf = doc.tobytes()

    seed = {
        "url": "https://indiacode.gov.in/server/api/core/bitstreams/0d5654a4-6119-4ef2-98d5-2a2fecd979dc/content",
        "title": "The Code on Social Security, 2020 (Act No. 36 of 2020)",
        "document_type": "Consolidated Legislation",
        "jurisdiction": "Central",
    }
    with patch("app.services.legal_discovery_service.extract_text_from_pdf") as mock_extract:
        mock_extract.return_value = (str(tmp_path / "ss.txt"), 113, "TEXT_EXTRACTED", 113, 0, 0.5)
        res = process_seed_document(seed, {"name": "India Code", "jurisdiction": "Central"}, db, download_fn=lambda u: ss_pdf)

    assert res["status"] == "NEW"
    assert res["processing_status"] == "EXTRACTED"


def test_scanned_pdf_triggers_ocr_identity_verification():
    """Scanned image-only PDFs must invoke ocr_page to verify actual document identity."""
    import fitz
    from PIL import Image
    import io
    from app.services.legal_recovery_service import verify_pdf_document_identity

    # Create a real 1-page PDF containing an embedded image and zero digital text
    img_buf = io.BytesIO()
    Image.new("RGB", (100, 100), color="white").save(img_buf, format="PNG")
    doc = fitz.open()
    page = doc.new_page()
    page.insert_image(fitz.Rect(10, 10, 90, 90), stream=img_buf.getvalue())
    scanned_pdf = doc.tobytes()

    with patch("app.services.ocr_service.ocr_page", return_value="OFFICE OF THE COMMISSIONER LABOUR DELHI MINIMUM WAGES DEARNESS ALLOWANCE ORDER 2025") as mock_ocr:
        ok, msg = verify_pdf_document_identity(
            scanned_pdf,
            expected_title="Revision of Dearness Allowance and Minimum Wages in Delhi",
            expected_doc_type="Notification",
            expected_jurisdiction="State - Delhi",
        )
    assert ok is True
    mock_ocr.assert_called_once()

    with patch("app.services.ocr_service.ocr_page", return_value="COMPLETELY UNRELATED MUNICIPAL TAX RECEIPT 2020"):
        ok_bad, reason = verify_pdf_document_identity(
            scanned_pdf,
            expected_title="Revision of Dearness Allowance and Minimum Wages in Delhi",
            expected_doc_type="Notification",
            expected_jurisdiction="State - Delhi",
        )
    assert ok_bad is False
    assert "mismatch" in reason.lower()
