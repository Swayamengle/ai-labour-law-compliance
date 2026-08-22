import sys
import os
sys.path.insert(0, os.path.abspath('.'))
from app.services.pdf_report_service import generate_pdf_report
findings = [
    {
        'topic': 'Working Hours',
        'status': 'POTENTIALLY_NON_COMPLIANT',
        'risk_level': 'HIGH',
        'applicability_conditions': 'Applies to IT staff',
        'contract_evidence': 'Employee must work “10 hours” daily.',
        'law_evidence': 'Factories Act restricts to 9 hours.',
        'analysis': 'The contract violates Section 51 by demanding 10 hrs/day. Also costs ₹500 penalty.',
        'recommendation': 'Update to 9 hours.',
        'citations': [{'id': '1', 'filename': 'law.pdf', 'metadata': {'chunk_number': 3}}]
    }
]
try:
    buffer = generate_pdf_report(findings, 'Employment_Contract.pdf')
    with open('test_output.pdf', 'wb') as f:
        f.write(buffer.getvalue())
    print('SUCCESS')
except Exception as e:
    import traceback
    traceback.print_exc()
