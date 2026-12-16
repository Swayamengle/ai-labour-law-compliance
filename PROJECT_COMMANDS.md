# AI Labour Law Compliance Project Commands

## Start Backend

### 1. Open Terminal

cd backend

### 2. Activate Virtual Environment

Windows PowerShell

.\venv\Scripts\Activate.ps1

Windows CMD

venv\Scripts\activate

### 3. Start FastAPI Server

uvicorn app.main:app --reload

If successful, you should see:

Application startup complete.
Uvicorn running on http://127.0.0.1:8000

### 4. Open Swagger UI

http://127.0.0.1:8000/docs

## PostgreSQL
Inside terminal:

psql -U postgres -d legal_ai_db



Open SQL Shell (psql).

Connect using:

Server: localhost
Database: postgres
Port: 5432
Username: postgres
Password: <postgres123>

## Make account admin

UPDATE users
SET role = 'admin/user'
WHERE email = 'yourgmail@gmail.com';

To verify it use

SELECT email, username, role
FROM users
WHERE email = 'yourgmail@gmail.com';

## Install a New Package

pip install package_name

Maintain direct dependencies in `backend/requirements.txt` (encoded as UTF-8, not UTF-16). If capturing installed versions in PowerShell, specify UTF-8 explicitly rather than raw `>` redirection:

pip freeze | Out-File -FilePath requirements-lock.txt -Encoding utf8

## Restart Backend

Stop the server:

Ctrl + C

Start again:

uvicorn app.main:app --reload --reload-dir app

## Git Commands

Check repository status:

git status

Add all changes:

  

Commit:

git commit -m "Your commit message"

Push:

git push

## Current Tech Stack

- React + TypeScript
- Tailwind CSS
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- JWT Authentication
- LangChain
- ChromaDB
- PyMuPDF
- PaddleOCR

## Completed

- Database Setup
- SQLAlchemy Setup
- Alembic Migration
- User Model
- User Registration
- Password Hashing
- JWT Authentication
- Protected Routes

## Upcoming Modules

1. PDF Upload API
2. PDF Text Extraction
3. OCR Fallback
4. Text Chunking
5. ChromaDB Integration
6. Labour Law Knowledge Base
7. RAG Pipeline
8. Compliance Engine
9. AI Report Generation
10. React Dashboard

---

# Frontend

## Start Frontend

### 1. Open a New Terminal

Keep the backend terminal running.

Open a **new PowerShell / Command Prompt** window.

### 2. Go to the Frontend Directory

    cd frontend

### 3. Install Frontend Dependencies

Run this the first time, or whenever `package.json` changes:

    npm install

### 4. Start the React Development Server

    npm run dev

If successful, you should see something similar to:

    VITE ready

    Local: http://localhost:5173/

### 5. Open the Application

Open:

    http://localhost:5173

The frontend communicates with the FastAPI backend running on:

    http://127.0.0.1:8000

### 6. Stop the Frontend

Press:

    Ctrl + C

---

## Frontend Commands

### Install Dependencies

    cd frontend
    npm install

### Start Development Server

    npm run dev

### Build Production Version

    npm run build

### Preview Production Build

    npm run preview

### TypeScript Check

    npx tsc --noEmit

### Run Playwright E2E Tests

    npx playwright test

### Run Playwright Smoke Test

    npx playwright test tests/e2e/smoke.spec.ts

### Run Full E2E Test

    npx playwright test tests/e2e/full_e2e.spec.ts

### Install Playwright Chromium

Only required if the Playwright browser has not been installed:

    npx playwright install chromium

---
Legal AI — LAN Hosting Commands

This is for running the Legal AI project on your Windows laptop and allowing a tester on the same Wi-Fi/network to use the frontend. The tester does not need the backend, Python, Node.js, VS Code, or project files.

Current LAN IP:
192.168.0.144

Backend: port 8000
Frontend: port 5173

1. Start Backend

Open PowerShell:

cd C:\Users\swaya\OneDrive\Desktop\Legal-ai-project\backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000

Keep this terminal open.

If PowerShell blocks activation:

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1

Verify from your laptop:

http://localhost:8000/docs

Verify from the tester's laptop:

http://192.168.0.144:8000/docs

2. Configure Frontend for LAN

Open a second PowerShell:

cd C:\Users\swaya\OneDrive\Desktop\Legal-ai-project\frontend

Create/edit:

.env.local

Put this inside:

VITE_API_URL=http://192.168.0.144:8000

Do not commit .env.local if it contains machine-specific settings. Make sure it is in .gitignore.

3. Start Frontend

cd C:\Users\swaya\OneDrive\Desktop\Legal-ai-project\frontend
npm run dev -- --host 0.0.0.0

Vite should show a Network URL similar to:

http://192.168.0.144:5173/

Keep this terminal open.

4. URL to Give the Tester

Give them ONLY:

http://192.168.0.144:5173

They open it in their browser.

They do not need to open the backend URL.

5. Windows Firewall

If the tester cannot connect, run PowerShell as Administrator:

New-NetFirewallRule -DisplayName "Legal AI Backend 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow

New-NetFirewallRule -DisplayName "Legal AI Frontend 5173" -Direction Inbound -Protocol TCP -LocalPort 5173 -Action Allow

6. Quick Start — Every Testing Session

Terminal 1

cd C:\Users\swaya\OneDrive\Desktop\Legal-ai-project\backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000

Terminal 2

cd C:\Users\swaya\OneDrive\Desktop\Legal-ai-project\frontend
npm run dev -- --host 0.0.0.0

Tester

Open:

http://192.168.0.144:5173

7. If Your IP Changes

Run:

ipconfig

Find the IPv4 Address under:

Wireless LAN adapter Wi-Fi

If it changes, for example to 192.168.0.150, update .env.local:

VITE_API_URL=http://192.168.0.150:8000

Then restart Vite:

CTRL+C

and:

npm run dev -- --host 0.0.0.0

The tester URL also becomes:

http://192.168.0.150:5173

8. Important: Restart Vite After .env.local Changes

Stop Vite:

CTRL+C

Then restart:

npm run dev -- --host 0.0.0.0

Vite environment variables are loaded when the dev server starts.

9. Normal Localhost Development

Your localhost development should remain unchanged because the frontend uses the fallback:

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

For normal local development, remove/rename the LAN .env.local setting if necessary and run:

npm run dev

The frontend will use:

http://localhost:8000

10. If Tester Gets "Backend Not Connected"

Check:

Backend running

uvicorn app.main:app --host 0.0.0.0 --port 8000

Backend reachable from tester

http://192.168.0.144:8000/docs

Frontend running on LAN

npm run dev -- --host 0.0.0.0

.env.local

VITE_API_URL=http://192.168.0.144:8000

Restart frontend after changing .env.local

CTRL+C

npm run dev -- --host 0.0.0.0

Firewall

Get-NetFirewallRule -DisplayName "Legal AI Backend 8000"
Get-NetFirewallRule -DisplayName "Legal AI Frontend 5173"

If needed, recreate the rules:

New-NetFirewallRule -DisplayName "Legal AI Backend 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
New-NetFirewallRule -DisplayName "Legal AI Frontend 5173" -Direction Inbound -Protocol TCP -LocalPort 5173 -Action Allow

11. Stop Hosting

When testing is finished, press:

CTRL+C

in the frontend terminal and backend terminal.

The tester will no longer be able to access the application.

12. Important Limitation

This is LAN hosting, not permanent public hosting.

It works while:

Your laptop is connected to the network.

The tester is on the same network.

The backend is running.

The frontend is running.

Firewall/network rules allow the connection.

It does not provide a permanent public URL.

Do not expose the development backend directly to the public internet. For public deployment, use a proper production deployment with HTTPS and appropriate security configuration.

# Labour Law PDF Ingestion

## Official Labour Law PDFs

Official Indian labour-law PDFs should be downloaded from authoritative government sources such as:

- Ministry of Labour & Employment
- India Code
- Other official Government of India sources

Place the PDFs in:

    backend/data/legal/sources/

Example:

    backend/
    └── data/
        └── legal/
            ├── sources/
            │   ├── The Code on Wages, 2019 (No. 29 of 2019).pdf
            │   └── The Industrial Relations Code, 2020 (No. 35 of 2020).pdf
            ├── cleaned/
            └── registry.json

## Ingest Labour Law PDFs

First activate the virtual environment:

    .\venv\Scripts\Activate.ps1

Then run from `backend/` (or from repo root with `.\backend\venv\Scripts\python.exe backend\scripts\ingest_labour_laws.py`):

    .\venv\Scripts\python.exe scripts\ingest_labour_laws.py

This command scans the labour-law source directory and updates the `labour_laws` ChromaDB collection.

## Adding a New Labour Law PDF

Simply place the new official PDF inside:

    backend/data/legal/sources/

Then run from `backend/` (or from repo root with `.\backend\venv\Scripts\python.exe backend\scripts\ingest_labour_laws.py`):

    .\venv\Scripts\python.exe scripts\ingest_labour_laws.py

The system automatically detects that the PDF is new.

Example:

    Existing PDF → SKIPPED
    New PDF      → NEW

Only the new PDF will go through extraction, chunking, embedding, and ChromaDB storage.

## Running Ingestion Again

It is safe to run:

    python scripts\ingest_labour_laws.py

again.

If the PDFs have not changed, they will be reported as:

    SKIPPED

The extraction, OCR, chunking, embedding, and ChromaDB storage pipeline will not run again for unchanged PDFs.

## Updating an Existing Labour Law PDF

If an official PDF is replaced or updated, keep the same filename and replace the old PDF inside:

    backend/data/legal/sources/

Then run from `backend/` (or from repo root with `.\backend\venv\Scripts\python.exe backend\scripts\ingest_labour_laws.py`):

    .\venv\Scripts\python.exe scripts\ingest_labour_laws.py

The system calculates the PDF's SHA-256 hash.

If the content has changed, the PDF is reported as:

    UPDATED

The old ChromaDB chunks are removed and the new version is processed and stored.

This prevents stale chunks from an older version of the PDF from remaining in the knowledge base.

## Ingestion Statuses

### NEW

The PDF has not been ingested before.

    NEW

The PDF is extracted, chunked, embedded, and stored in ChromaDB.

### SKIPPED

The PDF was already ingested and its contents have not changed.

    SKIPPED

No extraction, OCR, chunking, embedding, or ChromaDB storage is performed again.

### UPDATED

The PDF already exists in the registry but its SHA-256 hash has changed.

    UPDATED

The new PDF is processed and the old ChromaDB chunks are replaced.

### FAILED

The PDF could not be successfully processed.

    FAILED

The registry is not updated as a successful ingestion, so the PDF can be retried during the next ingestion run.

## Labour Law Registry

The ingestion system maintains:

    backend/data/legal/registry.json

The registry records information about successfully ingested PDFs, including:

- document ID
- SHA-256 hash
- ingestion time
- chunk count
- page count
- extraction status

The registry is used to determine whether a PDF should be:

    NEW
    SKIPPED
    UPDATED

Do not manually edit the registry unless necessary.

If the registry does not exist, the system treats the run as a first ingestion.

If the registry exists but is corrupted or unreadable, ingestion stops instead of treating all PDFs as new.

## Delete a Labour Law from ChromaDB

A developer-only function is available:

    delete_labour_law(document_id)

This removes:

- all ChromaDB chunks belonging to the document
- the corresponding registry entry

It only operates on:

    labour_laws

It does NOT delete the physical PDF.

The physical PDF remains inside:

    backend/data/legal/sources/

## Find a Document ID

Open:

    backend/data/legal/registry.json

Example:

    {
        "The Code on Wages, 2019 (No. 29 of 2019).pdf": {
            "document_id": 9384001
        }
    }

The document ID in this example is:

    9384001

## Delete a Labour Law

Run:

    python -c "from app.services.labour_law_ingest_service import delete_labour_law; print(delete_labour_law(9384001))"

Replace `9384001` with the actual document ID.

The deletion removes the document from ChromaDB and the registry, but does not delete the source PDF.

## Completely Remove a Labour Law

To completely remove a labour-law source:

### 1. Delete it from ChromaDB and the registry

    python -c "from app.services.labour_law_ingest_service import delete_labour_law; print(delete_labour_law(DOCUMENT_ID))"

### 2. Delete the physical PDF

Delete the corresponding PDF from:

    backend/data/legal/sources/

### 3. Verify

Run from `backend/`:

    .\venv\Scripts\python.exe scripts\ingest_labour_laws.py

The removed PDF should no longer be detected.

## Important Labour Law Ingestion Rules

- Use official Indian government/legal sources whenever possible.
- Put labour-law PDFs only inside `backend/data/legal/sources/`.
- Use `.\venv\Scripts\python.exe scripts\ingest_labour_laws.py` from `backend/` after adding or replacing PDFs.
- Do not manually add chunks to ChromaDB.
- Do not manually create embeddings.
- Do not manually delete ChromaDB files.
- Do not manually delete the registry during normal operation.
- Labour-law data is stored in the `labour_laws` ChromaDB collection.
- Employment documents use the separate `employment_contracts` collection.
- Labour-law ingestion and deletion must not modify `employment_contracts`.
- The physical PDF is never deleted automatically by the ingestion system.
- Unchanged PDFs are skipped automatically.
- Changed PDFs are detected using SHA-256.
- Failed PDFs can be retried by running the ingestion command again.