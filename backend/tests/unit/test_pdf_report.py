import fitz

from app.services.pdf_report_service import generate_pdf_report


def test_generate_pdf_report_deterministic_content():
    sample_findings = [
        {
            "topic": "Minimum Wage",
            "status": "POTENTIALLY_NON_COMPLIANT",
            "risk_level": "HIGH",
            "applicability_conditions": "Applies to all scheduled employments.",
            "contract_evidence": "The contract pays 5000 INR per month, which is below the minimum wage.",
            "law_evidence": "Minimum Wages Act 1948 requires adherence to state-notified rates.",
            "analysis": "5000 INR is far below the typical state minimum wage.",
            "recommendation": "Increase the base salary.",
            "citations": [{"id": 1, "filename": "contract.pdf", "metadata": {"chunk_number": 2}}],
        },
        {
            "topic": "Notice Period",
            "status": "COMPLIANT",
            "risk_level": "LOW",
            "applicability_conditions": "Standard employment.",
            "contract_evidence": "The contract requires 30 days notice.",
            "law_evidence": "Usually 30 days is acceptable.",
            "analysis": "Notice period aligns with standard practices.",
            "recommendation": "None.",
            "citations": [],
        },
    ]

    pdf_bytes = generate_pdf_report(sample_findings, "Test_Employment_Contract.pdf")
    pdf_bytes.seek(0)

    doc = fitz.open(stream=pdf_bytes.read(), filetype="pdf")
    text = "".join(page.get_text() for page in doc)
    doc.close()

    assert "Legal AI Compliance Report" in text
    assert "Test_Employment_Contract.pdf" in text
    assert "Minimum Wage" in text
    assert "POTENTIALLY_NON_COMPLIANT" in text
    assert "HIGH" in text
    assert "Applies to all scheduled employments." in text
    assert "contract.pdf" in text
    assert "Notice Period" in text
    assert "Disclaimer:" in text


def test_generate_pdf_report_sanitizes_unicode_symbols():
    findings = [
        {
            "topic": "Working Hours",
            "status": "POTENTIALLY_NON_COMPLIANT",
            "risk_level": "HIGH",
            "applicability_conditions": "Applies to IT staff",
            "contract_evidence": "Employee must work “10 hours” daily.",
            "law_evidence": "Factories Act restricts to 9 hours.",
            "analysis": "Violates limit and imposes ₹500 penalty • clause 4.",
            "recommendation": "Update to 9 hours.",
            "citations": [{"id": "1", "filename": "law.pdf", "metadata": {"chunk_number": 3}}],
        }
    ]

    pdf_bytes = generate_pdf_report(findings, "Employment_Contract.pdf")
    raw = pdf_bytes.getvalue()
    assert raw.startswith(b"%PDF-")
    assert len(raw) > 500
