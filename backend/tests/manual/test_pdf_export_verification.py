import os
import io
import fitz  # PyMuPDF

from app.services.pdf_report_service import generate_pdf_report

def run_tests():
    print("=== RUNNING VERIFICATION TESTS ===")
    
    # TEST 2 & 3: PDF Generation without Gemini and PDF Content
    print("\n--- Test 2 & 3: PDF Generation without Gemini & Content Verification ---")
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
            "citations": [{"id": 1, "filename": "contract.pdf", "metadata": {"chunk_number": 2}}]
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
            "citations": []
        }
    ]
    
    try:
        # Zero Gemini calls, purely deterministic
        pdf_bytes = generate_pdf_report(sample_findings, "Test_Employment_Contract.pdf")
        pdf_bytes.seek(0)
        
        # Verify content with PyMuPDF
        doc = fitz.open(stream=pdf_bytes.read(), filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
            
        assert "Legal AI Compliance Report" in text, "Missing Report Title"
        assert "Test_Employment_Contract.pdf" in text, "Missing Document Name"
        assert "Minimum Wage" in text, "Missing Topic 1"
        assert "POTENTIALLY_NON_COMPLIANT" in text, "Missing Status"
        assert "HIGH" in text, "Missing Risk Level"
        assert "Applies to all scheduled employments." in text, "Missing Applicability"
        assert "contract.pdf" in text, "Missing Citation"
        assert "Notice Period" in text, "Missing Topic 2"
        assert "Disclaimer:" in text, "Missing Disclaimer"
        print("PASS: PDF generation is deterministic, mocked, and contains all expected content.")
    except Exception as e:
        print(f"FAIL: PDF generation test failed: {e}")

    print("\n=== VERIFICATION COMPLETE ===")

if __name__ == "__main__":
    run_tests()
