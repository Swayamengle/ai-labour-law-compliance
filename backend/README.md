# LexJuris Backend

FastAPI + PostgreSQL + SQLAlchemy + Alembic + ChromaDB backend for Indian labour law compliance analysis.

## Running Locally

From `backend/`:

```powershell
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --reload-dir app
```

## Data Layout

- `data/legal/sources/` — Canonical Indian labour law PDFs (bundled, discovered, and manually uploaded, deduplicated by content hash)
- `data/legal/cleaned/` — Cleaned legal texts
- `data/legal/registry.json` — Ingestion registry and provenance metadata
- `data/documents/uploads/` — New user-uploaded contracts/documents (legacy originals remain in `uploads/`)
- `data/documents/cleaned/` — Cleaned user document texts (strictly separated from `data/legal/`)
- `data/tmp/extracted/` — Temporary raw extracted text; auto-deleted after cleaned text verification and ChromaDB indexing succeed (override via `KEEP_RAW_EXTRACTED=true`)
- `chroma_db/` — Persistent ChromaDB collections (`labour_laws`, `employment_contracts`)

## Running Tests

```powershell
.\venv\Scripts\python.exe -m pytest --collect-only -q
.\venv\Scripts\python.exe -m pytest -q
```

See [tests/README.md](tests/README.md) for test suites (`unit/`, `api/`, `integration/`, `manual/`, `fixtures/`).
