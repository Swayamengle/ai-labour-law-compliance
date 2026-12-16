import os
import sys
import json
import hashlib
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.core.config import TEST_RESULTS_DIR
from app.main import app
from app.auth.dependencies import get_admin_user
from app.models.user import User
from app.services.vector_store_service import _get_collection, COLLECTION_NAME
from app.services.rag_service import LABOUR_LAW_COLLECTION_NAME
from app.services.labour_law_ingest_service import LABOUR_LAW_REGISTRY_PATH

# Override auth dependency
app.dependency_overrides[get_admin_user] = lambda: User(id=1, username="admin", role="ADMIN")

client = TestClient(app)

print("--- TESTING DUPLICATE UPLOAD BEHAVIOUR ---")

out_dir = TEST_RESULTS_DIR / "manual"
out_dir.mkdir(parents=True, exist_ok=True)
dummy_pdf_path = out_dir / "test_dup_pdf.pdf"
with open(dummy_pdf_path, "wb") as f:
    f.write(b"Dummy PDF Content for Duplicate Test")

# Test 1: Upload a new PDF
print("1. Uploading genuinely new PDF...")
with open(dummy_pdf_path, "rb") as f:
    response = client.post(
        "/admin/knowledge-base/upload",
        files={"files": ("test_dup_pdf.pdf", f, "application/pdf")}
    )
print(f"Response: {response.status_code} - {response.json()}")
assert response.status_code == 200
assert "test_dup_pdf.pdf" in response.json()["saved_files"]
assert len(response.json()["skipped_files"]) == 0

# Need to ingest it so it's in the registry
print("Ingesting...")
client.post("/admin/knowledge-base/ingest")
# wait a bit for background task? Or just manually run it for testing
from app.api.admin_kb import run_ingestion_task
run_ingestion_task()

# Check registry
with open(LABOUR_LAW_REGISTRY_PATH, "r", encoding="utf-8") as f:
    registry = json.load(f)
assert "test_dup_pdf.pdf" in registry
chunk_count_before = registry["test_dup_pdf.pdf"]["chunk_count"]

# Test 2: Upload exact same PDF again
print("2. Uploading the exact same PDF again...")
with open(dummy_pdf_path, "rb") as f:
    response2 = client.post(
        "/admin/knowledge-base/upload",
        files={"files": ("test_dup_pdf.pdf", f, "application/pdf")}
    )
print(f"Response: {response2.status_code} - {response2.json()}")
assert response2.status_code == 200
assert len(response2.json()["saved_files"]) == 0
assert len(response2.json()["skipped_files"]) == 1
assert response2.json()["skipped_files"][0]["filename"] == "test_dup_pdf.pdf"
print("SUCCESS: Duplicate detection returned the skipped file!")

# Check registry again to ensure no duplicate
with open(LABOUR_LAW_REGISTRY_PATH, "r", encoding="utf-8") as f:
    registry_after = json.load(f)
assert registry_after["test_dup_pdf.pdf"]["chunk_count"] == chunk_count_before

# Clean up
client.delete(f"/admin/knowledge-base/{registry['test_dup_pdf.pdf']['document_id']}")
dummy_pdf_path.unlink()

print("ALL DUPLICATE UPLOAD TESTS PASSED SUCCESSFULLY!")
