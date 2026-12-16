# Backend Tests

All backend automated tests live under `backend/tests/`.

## Structure

- `unit/` — Fast deterministic unit tests (`test_compliance_engine.py`, `test_pdf_report.py`)
- `api/` — FastAPI route/endpoint tests using `TestClient` and in-memory SQLite (`test_auth.py`, `test_account_isolation.py`, `test_chat_documents.py`, `test_recovery.py`, `test_support.py`)
- `integration/` — Multi-component service, ingestion, recovery, and pipeline tests (`test_legal_discovery_ingest.py`, `test_legal_sources_and_sync.py`, `test_recovery_and_coverage.py`, `test_data_pipeline_cleanup.py`)
- `fixtures/` — Shared static test fixture files
- `conftest.py` — Shared `pytest` fixtures and `autouse` `tmp_path` data directory isolation

## Running Automated Tests (`pytest`)

From the `backend/` directory:

```powershell
# Collect tests without running
.\venv\Scripts\python.exe -m pytest --collect-only -q

# Run the full automated test suite
.\venv\Scripts\python.exe -m pytest -q

# Run a specific suite
.\venv\Scripts\python.exe -m pytest tests/unit -q
.\venv\Scripts\python.exe -m pytest tests/api -q
.\venv\Scripts\python.exe -m pytest tests/integration -q
```
