import os
import sys
import json
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.stdout.reconfigure(encoding='utf-8')

from app.services.vector_store_service import _get_collection
from app.services.labour_law_ingest_service import (
    LABOUR_LAW_REGISTRY_PATH, 
    LABOUR_LAW_SOURCE_DIR, 
    LABOUR_LAW_EXTRACTED_DIR,
    LABOUR_LAW_COLLECTION_NAME,
    ingest_single_labour_law,
    delete_labour_law,
    _load_registry,
    _save_registry
)

print('--- VERIFICATION SCRIPT ---')

dummy_pdf = LABOUR_LAW_SOURCE_DIR / 'test_deletion_audit.pdf'
stem = dummy_pdf.stem

# 1. Create dummy PDF
if not dummy_pdf.exists():
    LABOUR_LAW_SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=12)
    pdf.cell(0, 10, "This is a dummy labour law for testing deletion.")
    pdf.output(str(dummy_pdf))
    print("Created dummy PDF.")

# 2. Ingest
print("Ingesting dummy PDF...")
result = ingest_single_labour_law(dummy_pdf)
document_id = result['document_id']

# Update registry manually since we bypass ingest_all
registry = _load_registry()
registry[dummy_pdf.name] = {
    "filename": dummy_pdf.name,
    "document_id": document_id,
    "chunk_count": result["chunk_count"],
}
_save_registry(registry)

print(f"Ingested as document_id = {document_id}")

# 3. Verify existences BEFORE deletion
collection = _get_collection(LABOUR_LAW_COLLECTION_NAME)
chunks = collection.get(where={'document_id': document_id})
assert len(chunks['ids']) > 0, "Chunks were not added to ChromaDB!"
assert dummy_pdf.exists(), "Source PDF is missing!"
extracted_path = LABOUR_LAW_EXTRACTED_DIR / f"labourlaw_{stem}.txt"
assert extracted_path.exists(), "Extracted text file is missing!"
registry = _load_registry()
assert dummy_pdf.name in registry, "Registry entry missing!"
print("Pre-deletion verification passed. All artifacts exist.")

# 4. Trigger Deletion (mimicking admin_kb.py)
print("Executing deletion logic...")
delete_result = delete_labour_law(document_id)
registry_key = delete_result.get("registry_key")
if registry_key:
    physical_path = LABOUR_LAW_SOURCE_DIR / registry_key
    if physical_path.exists():
        physical_path.unlink()
    try:
        stem_reg = Path(registry_key).stem
        ext_path = LABOUR_LAW_EXTRACTED_DIR / f"labourlaw_{stem_reg}.txt"
        if ext_path.exists():
            ext_path.unlink()
    except Exception as e:
        pass

# 5. Verify existences AFTER deletion
print("Verifying artifacts are gone...")
chunks_after = collection.get(where={'document_id': document_id})
assert len(chunks_after['ids']) == 0, f"ChromaDB still has {len(chunks_after['ids'])} chunks!"
assert not dummy_pdf.exists(), "Source PDF was not deleted!"
assert not extracted_path.exists(), "Extracted text file was not deleted!"
registry_after = _load_registry()
assert dummy_pdf.name not in registry_after, "Registry entry was not deleted!"

print('--- VERIFICATION SUCCESS ---')
