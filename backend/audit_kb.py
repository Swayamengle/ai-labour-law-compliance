import os
import sys
import json
from pathlib import Path

sys.path.insert(0, os.path.abspath('.'))

from app.services.vector_store_service import _get_collection
from app.services.labour_law_ingest_service import LABOUR_LAW_REGISTRY_PATH, LABOUR_LAW_SOURCE_DIR, LABOUR_LAW_EXTRACTED_DIR, LABOUR_LAW_COLLECTION_NAME

print('--- AUDIT SCRIPT ---')

registry = {}
if LABOUR_LAW_REGISTRY_PATH.exists():
    with open(LABOUR_LAW_REGISTRY_PATH, 'r', encoding='utf-8') as f:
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

# Let's check extracted files
if LABOUR_LAW_EXTRACTED_DIR.exists():
    extracted_files = list(LABOUR_LAW_EXTRACTED_DIR.glob('*.txt'))
    print(f'Found {len(extracted_files)} extracted files.')
    # Find ones not in registry
    registry_stems = {Path(key).stem for key in registry.keys()}
    for txt in extracted_files:
        stem = txt.stem.replace('labourlaw_', '')
        if stem not in registry_stems:
            print(f'  - ORPHAN EXTRACTED FILE: {txt.name}')

print('--- END AUDIT ---')
