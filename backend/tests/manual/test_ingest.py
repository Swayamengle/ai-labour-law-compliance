import os
import sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.stdout.reconfigure(encoding='utf-8')

from app.core.config import LEGAL_SOURCES_DIR
from app.services.labour_law_ingest_service import ingest_single_labour_law, _infer_metadata
from app.services.vector_store_service import _get_collection
from app.services.rag_service import LABOUR_LAW_COLLECTION_NAME

def run_tests():
    print("--- 1. Testing Metadata Inference ---")
    dummy_pdf = LEGAL_SOURCES_DIR / "employment-agreement-project.pdf"
    meta = _infer_metadata(dummy_pdf)
    print(f"Inferred Metadata: {meta}")
    assert meta["year"] is None, "Year should be None for this file!"

    print("\n--- 2. Testing Ingestion Pipeline ---")
    if not dummy_pdf.exists():
        print(f"Error: PDF not found at {dummy_pdf}. Creating a dummy one for testing...")
        dummy_pdf.parent.mkdir(parents=True, exist_ok=True)
        # Create a tiny valid PDF so extraction passes
        from fpdf import FPDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("helvetica", size=12)
        pdf.cell(0, 10, "This is a dummy employment agreement for testing.")
        pdf.output(str(dummy_pdf))
        print("Created dummy PDF.")

    result = ingest_single_labour_law(dummy_pdf)
    print(f"Ingestion Result: {result}")
    
    assert result["chunk_count"] > 0, "Expected at least 1 chunk!"
    
    print("\n--- 3. Verifying ChromaDB Storage ---")
    doc_id = result["document_id"]
    collection = _get_collection(LABOUR_LAW_COLLECTION_NAME)
    res = collection.get(where={"document_id": doc_id})
    stored_chunks = len(res['ids'])
    print(f"Stored chunks in ChromaDB for doc_id {doc_id}: {stored_chunks}")
    
    assert stored_chunks == result["chunk_count"], "Mismatch between ingested and stored chunks!"
    
    print("\nALL INGESTION TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
