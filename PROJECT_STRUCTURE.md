# Project Structure Guide

This guide explains where everything lives in **LexJuris (AI Labour Law Compliance Platform)**, which data is tracked in Git vs kept local-only, how documents flow through the AI/RAG pipeline, and where to add new code or tests.

## Folder Tree

```text
.
├── README.md                     # Project overview, setup, and workflow summary
├── PROJECT_STRUCTURE.md          # This architecture & folder map
├── PROJECT_COMMANDS.md           # Operational PowerShell, LAN, and ingestion commands
├── PROJECT_ROADMAP.md            # Feature roadmap and completion checklist
├── AGENTS.md                     # Engineering rules and jurisdiction guidelines
├── LICENSE
├── backend/
│   ├── app/
│   │   ├── api/                  # FastAPI HTTP routers & endpoint controllers
│   │   ├── auth/                 # JWT handlers, password hashing, auth dependencies
│   │   ├── config/               # Config package placeholder
│   │   ├── core/                 # Central path config & runtime settings (config.py)
│   │   ├── database/             # SQLAlchemy engine, session, declarative Base
│   │   ├── models/               # SQLAlchemy ORM models
│   │   ├── prompts/              # System prompt templates
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── services/             # Business logic: RAG, OCR, cleaning, compliance, discovery
│   │   └── utils/                # Shared helper utilities
│   ├── alembic/                  # Alembic database schema migrations
│   ├── data/
│   │   ├── legal/                # TRACKED: official Indian labour law PDFs, cleaned texts, registry.json
│   │   ├── documents/            # LOCAL-ONLY: user-uploaded originals & cleaned contract texts
│   │   └── tmp/                  # LOCAL-ONLY: temporary raw extracted text (auto-deleted on success)
│   ├── uploads/                  # LOCAL-ONLY: legacy user-uploaded originals
│   ├── chroma_db/                # LOCAL-ONLY: persistent ChromaDB vector collections
│   ├── scripts/                  # Maintained backend maintenance & KB scripts
│   ├── tests/
│   │   ├── unit/                 # Fast deterministic unit tests
│   │   ├── api/                  # FastAPI endpoint tests (TestClient + in-memory SQLite)
│   │   ├── integration/          # Multi-service ingestion, recovery, sync & pipeline tests
│   │   ├── fixtures/             # Static test fixtures
│   │   └── conftest.py           # Shared pytest fixtures & temp-dir isolation
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                  # Axios API client wrappers
│   │   ├── components/           # Feature UI components (admin, chat, compliance, documents, etc.)
│   │   ├── context/              # React contexts (Auth, Chat, Settings, Support)
│   │   ├── hooks/                # Custom React hooks
│   │   ├── i18n/                 # UI localization JSON files
│   │   ├── pages/                # Route page components
│   │   └── types/                # Shared TypeScript interfaces
│   ├── public/
│   ├── tests/e2e/                # Playwright end-to-end specs
│   ├── package.json
│   └── playwright.config.ts
├── docs/
│   ├── research/                 # Project definition & research notes
│   ├── architecture/             # System & AI architecture docs
│   ├── ui/                       # Component tree & page design docs
│   ├── backend/                  # API & backend design docs
│   └── database/                 # ERD & table design docs
├── scripts/                      # Maintained repo-level i18n translation utilities
└── test-results/                 # Generated test outputs (only README.md & .gitkeep tracked)
```

> **Note on test layout:** `frontend/tests/` and `backend/tests/` remain inside their respective app folders because Playwright (`@playwright/test`) resolves `node_modules` upward from test files inside `frontend/`, while `pytest` resolves `app.*` imports and `pytest.ini` inside `backend/`. All generated test outputs from both suites route to root `test-results/`.

## Tracked vs. Local-Only Data

| Path | Git Status | Purpose |
|---|---|---|
| `backend/data/legal/sources/` | **Tracked** | Canonical Indian labour law PDFs (bundled, discovered, manual) |
| `backend/data/legal/cleaned/` | **Tracked** | Cleaned legal text files (`<slug>_<hash8>.cleaned.txt`) |
| `backend/data/legal/registry.json` | **Tracked** | Legal ingestion registry & source provenance metadata |
| `backend/data/documents/uploads/` | **Local-only** (`.gitignore`) | User-uploaded employment contracts/documents |
| `backend/data/documents/cleaned/` | **Local-only** (`.gitignore`) | Cleaned user document texts (`doc_<id>_<hash8>.cleaned.txt`) |
| `backend/uploads/` | **Local-only** (`.gitignore`) | Legacy user-uploaded originals referenced by older DB rows |
| `backend/data/tmp/extracted/` | **Local-only** (`.gitignore`) | Temporary raw extracted text; auto-deleted after cleaning/indexing succeeds |
| `backend/chroma_db/`, `chroma_db/` | **Local-only** (`.gitignore`) | Persistent ChromaDB vector store (`labour_laws`, `employment_contracts`) |
| `backend/.env`, `frontend/.env.local` | **Local-only** (`.gitignore`) | Environment secrets, DB URLs, API keys (use `frontend/.env.example` as template) |
| `test-results/*` | **Local-only** (`.gitignore` except `README.md` & `.gitkeep`) | Playwright reports/traces, pytest cache, coverage, manual outputs |

> **Warning:** Never commit `backend/data/documents/`, `backend/uploads/`, `chroma_db/`, `backend/chroma_db/`, `.env`, `test-results/` generated outputs, or any user document text.

## Document & Legal Data Flows

- **Legal Knowledge Flow (`labour_laws` collection)**:
  1. Official PDF placed or downloaded into `backend/data/legal/sources/`
  2. Page-level extraction via PyMuPDF / PaddleOCR writes raw temp text to `backend/data/tmp/extracted/`
  3. `text_cleaner.clean_text()` normalizes text and writes canonical output to `backend/data/legal/cleaned/`
  4. `chunk_service` splits text and `embedding_service` generates BGE embeddings
  5. Chunks and metadata store into ChromaDB `labour_laws` collection (and `backend/data/legal/registry.json` updates)
  6. Raw temp file in `backend/data/tmp/extracted/` is **auto-deleted** on success (retained only on failure for debugging)

- **User Contract / Document Flow (`employment_contracts` collection)**:
  1. Authenticated user uploads PDF/image -> validated and saved to `backend/data/documents/uploads/` (checked per `user_id` + SHA-256 to avoid duplicate processing within the same account)
  2. Page-level PyMuPDF / PaddleOCR writes raw temp text to `backend/data/tmp/extracted/`
  3. `text_cleaner.clean_text()` writes deterministic cleaned file to `backend/data/documents/cleaned/` (never `data/legal/`)
  4. Chunking (`chunk_service`) -> embeddings (`embedding_service`) -> ChromaDB `employment_contracts` store
  5. Raw temp file in `backend/data/tmp/extracted/` is **auto-deleted** after cleaned text verification and ChromaDB storage succeed (retained on failure; configurable via `KEEP_RAW_EXTRACTED=true`)

## Where to Add New Code & Assets

- **Backend API route**: `backend/app/api/<feature>.py` and register router in `backend/app/main.py`
- **Backend service / AI logic**: `backend/app/services/<feature>_service.py`
- **SQLAlchemy model / Pydantic schema**: `backend/app/models/<entity>.py` & `backend/app/schemas/<entity>.py` (+ Alembic migration in `backend/alembic/versions/`)
- **Frontend page / component**: `frontend/src/pages/<Page>.tsx` or `frontend/src/components/<area>/<Component>.tsx`
- **Official Indian legal source PDF**: `backend/data/legal/sources/` (then ingest from `backend/` via `.\venv\Scripts\python.exe scripts\ingest_labour_laws.py` or Admin KB UI)
- **Automated backend test**: `backend/tests/unit/`, `backend/tests/api/`, or `backend/tests/integration/`
- **Automated frontend E2E test**: `frontend/tests/e2e/<spec>.spec.ts`
- **Maintained operational script**: `backend/scripts/` (backend) or `scripts/` (repo-wide)
- **Architecture / design doc**: `docs/{research,architecture,ui,backend,database}/`

## Common Commands (PowerShell)

```powershell
# Run Backend (from backend/)
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --reload-dir app

# Run Frontend (from frontend/)
npm run dev

# Run Backend Automated Tests (from backend/)
.\venv\Scripts\python.exe -m pytest

# List / Run Frontend Playwright E2E Tests (from frontend/)
npx playwright test --list
npx playwright test tests/e2e/smoke.spec.ts

# Ingest Official Labour Law PDFs (from backend/)
.\venv\Scripts\python.exe scripts\ingest_labour_laws.py

# Check Git Working Tree & Tracked Status (from repo root)
git status --short
```
