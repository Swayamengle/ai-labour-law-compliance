"""
Diagnostic E2E script to verify batched Gemini API calls for compliance reports.
"""

import asyncio
import sys
import logging
import os
import json
from unittest.mock import patch, MagicMock

# Set a fake API key before importing gemini_service
os.environ["GEMINI_API_KEY"] = "fake-api-key"

from app.services.compliance_service import generate_compliance_report
from app.services import gemini_service

logging.basicConfig(level=logging.INFO)

class MockResponse:
    def __init__(self, text):
        self.text = text

api_call_count = 0
fallback_call_count = 0

def mock_generate_content(model, contents, config, **kwargs):
    global api_call_count, fallback_call_count
    
    api_call_count += 1
    
    # We can detect if it's a batch call or fallback call by checking if it asks for "TWO SEPARATE LEGAL TOPICS"
    if "TWO SEPARATE LEGAL TOPICS" in contents:
        # Batch call
        # Extract the topics being queried to generate a matching mock response
        import re
        topic_matches = re.findall(r"=== TOPIC \d+: (.*?) ===", contents)
        
        findings = []
        for topic in topic_matches:
            findings.append({
                "topic": topic,
                "status": "COMPLIANT",
                "contract_evidence": "Mock contract evidence [1].",
                "law_evidence": "Mock law evidence [2].",
                "analysis": "Mock analysis [1] [2].",
                "risk_level": "NONE",
                "recommendation": "Mock recommendation.",
                "applicability": "APPLICABLE",
                "applicability_conditions": "Mock conditions."
            })
            
        mock_json = json.dumps({"findings": findings})
        return MockResponse(text=mock_json)
    else:
        # Single-topic call (Fallback)
        fallback_call_count += 1
        
        import re
        topic_match = re.search(r"TOPIC TO EVALUATE: (.*?)\n", contents)
        topic = topic_match.group(1) if topic_match else "Unknown Topic"
        
        mock_json = json.dumps({
            "topic": topic,
            "status": "COMPLIANT",
            "contract_evidence": "Mock fallback contract evidence [1].",
            "law_evidence": "Mock fallback law evidence [2].",
            "analysis": "Mock fallback analysis [1] [2].",
            "risk_level": "NONE",
            "recommendation": "Mock fallback recommendation.",
            "applicability": "APPLICABLE",
            "applicability_conditions": "Mock fallback conditions."
        })
        return MockResponse(text=mock_json)

async def main():
    document_id = 78
    print(f"Running batched diagnostic E2E for document ID {document_id} with mocked API...")
    
    client = gemini_service._get_client()
    
    with patch.object(client.models, 'generate_content', side_effect=mock_generate_content):
        try:
            findings = await generate_compliance_report(document_id)
            
            print("\n--- BATCH DIAGNOSTIC RESULTS ---\n")
            print(f"Total findings returned: {len(findings)}\n")
            
            for idx, f in enumerate(findings):
                print(f"[{idx+1}] Topic: {f.topic}")
                print(f"    Status: {f.status}")
                print(f"    Presence: {f.presence_status}")
                print(f"    Applicability: {f.applicability}")
                print(f"    Citations Extracted: {len(f.citations)}")
                print("-" * 50)
                
            print("\n--- API VERIFICATION ---")
            print(f"Actual Gemini API requests made: {api_call_count}")
            print(f"Fallback single-topic requests made: {fallback_call_count}")
            print(f"Total findings: {len(findings)}")
            
        except Exception as e:
            print(f"Diagnostic failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
