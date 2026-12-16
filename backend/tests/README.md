# Backend Tests

All backend tests and verification scripts live under `backend/tests/`.

## Structure

- `unit/` — Pure unit tests with mocked dependencies (`test_compliance_engine.py`)
- `api/` — FastAPI route/endpoint tests using `TestClient` and in-memory SQLite (`test_auth.py`, `test_account_isolation.py`, `test_chat_documents.py`, `test_recovery.py`, `test_support.py`)
- `integration/` — Multi-component service, ingestion, recovery, and admin KB integration tests (`test_legal_discovery_ingest.py`, `test_legal_sources_and_sync.py`, `test_recovery_and_coverage.py`)
- `fixtures/` — Shared static test fixture files (`dummy_20_page.pdf`)
- `manual/` — Standalone manual verification and diagnostic scripts (excluded from `pytest` discovery via `pytest.ini` because many execute against live PostgreSQL, ChromaDB, or Gemini APIs at import/run time)
- `conftest.py` — Shared `pytest` fixtures (`db_engine`, `db`, `client`, `test_user_a`, `test_user_b`, `admin_user`)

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

## Running Manual Verification Scripts

Run individual scripts explicitly from `backend/` when needed (ensure PostgreSQL, `.env`, and ChromaDB data are ready):

```powershell
.\venv\Scripts\python.exe tests/manual/test_retrieval.py
```
