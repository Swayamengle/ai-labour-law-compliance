import os
import sys
import json
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import LEGAL_CLEANED_DIR, LEGAL_REGISTRY_PATH, LEGAL_SOURCES_DIR
from app.services.vector_store_service import _get_collection
from app.services.labour_law_ingest_service import LABOUR_LAW_COLLECTION_NAME

print('--- AUDIT SCRIPT ---')

registry = {}
if LEGAL_REGISTRY_PATH.exists():
    with open(LEGAL_REGISTRY_PATH, 'r', encoding='utf-8') as f:
        registry = json.load(f)

valid_doc_ids = {entry['document_id'] for entry in registry.values()}
print(f'Registry has {len(valid_doc_ids)} valid document IDs.')

collection = _get_collection(LABOUR_LAW_COLLECTION_NAME)
all_data = collection.get(include=['metadatas'])
all_metadatas = all_data.get('metadatas', [])

chroma_doc_ids = set()
for meta in all_metadatas:
    if meta and 'document_id' in meta:
        chroma_doc_ids.add(meta['document_id'])

print(f'ChromaDB has chunks for {len(chroma_doc_ids)} unique document IDs.')

orphans = chroma_doc_ids - valid_doc_ids
if orphans:
    print(f'ORPHANED DOCUMENT IDs IN CHROMADB: {orphans}')
    for doc_id in orphans:
        # Get count of chunks
        chunks = collection.get(where={'document_id': doc_id})
        filename = chunks['metadatas'][0].get('filename', 'Unknown') if chunks['metadatas'] else 'Unknown'
        print(f'  - doc_id: {doc_id}, chunks: {len(chunks["ids"])}, filename: {filename}')
else:
    print('No orphaned document chunks in ChromaDB.')

# Let's check cleaned files
if LEGAL_CLEANED_DIR.exists():
    cleaned_files = list(LEGAL_CLEANED_DIR.glob('*.cleaned.txt'))
    print(f'Found {len(cleaned_files)} cleaned legal files.')
    registered_cleaned = {Path(entry.get('cleaned_text_path', '')).name for entry in registry.values() if entry.get('cleaned_text_path')}
    for txt in cleaned_files:
        if txt.name not in registered_cleaned:
            print(f'  - UNREGISTERED CLEANED FILE: {txt.name}')

print('--- END AUDIT ---')
