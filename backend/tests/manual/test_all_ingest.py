import os
import sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.stdout.reconfigure(encoding='utf-8')

from app.services.labour_law_ingest_service import ingest_all_labour_laws

print('--- Running Ingestion for ALL Labour Laws ---')
results = ingest_all_labour_laws()
for r in results:
    if r['filename'] == 'employment-agreement-project.pdf':
        print(f"Found employment-agreement-project.pdf: Status = {r['status']}")
        assert r['status'] in ('NEW', 'UPDATED', 'SKIPPED')
print('DONE.')
