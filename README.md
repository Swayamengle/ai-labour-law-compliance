# AI Labour Law Compliance
## LexJuris AI — AI Framework for Predictive Legal Compliance and Risk Prevention
An AI-powered Legal Employment Contract Analyzer that extracts text from digital and scanned employment contracts and performs intelligent legal compliance analysis using Hybrid Retrieval-Augmented Generation (RAG).
The system also maintains a **developer-managed Indian labour-law knowledge base** containing official labour-law documents. These documents are processed separately and stored in a dedicated ChromaDB collection for legal question answering and Hybrid RAG-based compliance analysis.
> **Project Status:** Working final-year engineering prototype
> **Disclaimer:** LexJuris AI provides preliminary, explainable compliance assistance for educational and informational purposes. Its output is not legal advice and is not legally binding.
---
# Features
## Current Features
- User Authentication (JWT) and Secure Login System
- PDF Upload
- Digital PDF Text Extraction (PyMuPDF)
- Scanned/Mixed PDF OCR (PaddleOCR)
- Page-level PDF extraction and automatic scanned-content detection
- Extracted text storage
- PostgreSQL Database Integration
- SQLAlchemy ORM and Alembic Database Migrations
- Intelligent Text Chunking
- BGE Sentence Embeddings
- ChromaDB Vector Database and Semantic Search
- Gemini AI Integration
- Document-based RAG, Labour Law RAG, and Hybrid RAG
- Five-mode routing: general, document, labour-law, hybrid, and PDF export
- Nine-topic compliance engine with structured statuses
- Compliance report generation and PDF export
- Developer-only Labour Law Ingestion
- Separate Labour Law Source and Extraction Directories
- Separate `labour_laws` ChromaDB Collection
- Collection-wide Labour Law Semantic Search
- Legal Source Metadata in RAG Results
- Automated Legal Source Discovery
- React and TypeScript Frontend
- Legal Analysis Chat and Compliance Dashboard
- Multilingual Interface Support
- Voice Input and Read-Aloud
- Admin Dashboard and Knowledge-Base Management
- Support Workflows
- Swagger API Documentation
# Project Architecture
The system maintains two separate sources of knowledge:
1. User-uploaded employment documents
2. Developer-maintained Indian labour-law documents
These sources are intentionally kept separate in ChromaDB. This allows document-specific questions, general labour-law questions, and hybrid compliance questions requiring both contract clauses and legal provisions.
# User Employment Documents
Users upload employment contracts through the normal application workflow. Documents are processed and stored in the `employment_contracts` ChromaDB collection.
Retrieval is document-specific, meaning a question about a user's contract searches only the chunks belonging to that document.
```text
User Question → Query Embedding → employment_contracts
→ Relevant Contract Chunks → Gemini → Document-Based Answer
```
# Developer-Maintained Labour Law Knowledge Base
Indian labour-law documents are developer-managed. Normal users cannot upload, modify, or trigger ingestion of documents into the labour-law knowledge base.
Official labour-law PDFs are placed inside `indian_labour_law_sources/`. The developer can then run:
```bash
python scripts/ingest_labour_laws.py
```
Ingestion reuses the existing PDF extraction, OCR, chunking, embedding, and ChromaDB services. Labour-law documents are stored separately in the `labour_laws` ChromaDB collection.
```text
Official PDFs → Extraction / OCR → extracted/labour_laws/
→ Chunking → BGE Embeddings → ChromaDB → labour_laws
```
This keeps the legal knowledge base separate from user-uploaded documents.
# Labour Law RAG
The system can answer general Indian labour-law questions using the developer-maintained knowledge base.
For example: **What does the Code on Wages say about deductions from wages?**
```text
Question → Query Embedding → labour_laws
→ Relevant Legal Chunks → Gemini → Answer + Legal Sources
```
Retrieved legal sources preserve metadata such as act name, year, category, source PDF, chunk number, total chunks, and retrieval distance.
# Current RAG Components
The project has five routing modes: general, document, labour-law, hybrid, and PDF export.
## Document RAG
```text
User Question → employment_contracts → Contract Chunks
→ Gemini → Document Answer
```
## Labour Law RAG
```text
User Question → labour_laws → Labour Law Chunks
→ Gemini → Legal Answer + Sources
```
## Hybrid RAG
Hybrid RAG retrieves relevant information from both the user employment document and the Indian labour-law knowledge base.
For example: **"My employment contract allows a ₹5,000 deduction for absence. Is this compliant with Indian labour law?"**
The system retrieves the relevant contract clause and labour-law provisions, then provides both to Gemini as separate, clearly identified contexts.
```text
                         User Question
                              │
                 ┌────────────┴────────────┐
                 ▼                         ▼
          User Document              Labour Laws
                 ▼                         ▼
      employment_contracts            labour_laws
                 └────────────┬────────────┘
                              ▼
                       Hybrid Retrieval
                              ▼
                       Combined Context
                              ▼
                           Gemini
                              ▼
                  Compliance / Risk Analysis
```
---
# Compliance & Risk Assessment
Retrieved contract clauses and labour-law provisions are used for compliance analysis:
```text
Employment Contract → Relevant Clauses → Hybrid Context
→ Gemini → Compliance Analysis → Risk Findings → Report
```
The compliance engine evaluates nine fixed topics:
1. Salary Deductions and Withholdings
2. Minimum Wage and Remuneration
3. Working Hours and Overtime
4. Notice Period and Termination
5. Maternity Benefits
6. Leave and Holidays
7. Gratuity and Provident Fund
8. Confidentiality and Non-Compete
9. Disciplinary Action and Suspension
Each topic uses one of these statuses: `COMPLIANT`, `POTENTIALLY_NON_COMPLIANT`, `POTENTIALLY_MISSING`, `INSUFFICIENT_EVIDENCE`, or `UNDETERMINED`.
Implemented analysis includes clause analysis, labour-law comparison, compliance-gap detection, legal-risk identification, structured classification, explainable findings, AI recommendations, report generation, and PDF export.
# Developer Labour Law Ingestion
Labour-law PDFs are not uploaded through the normal user document system. The developer places official legal PDFs into `indian_labour_law_sources/` and runs:
```bash
python scripts/ingest_labour_laws.py
```
The ingestion pipeline is:
```text
PDF → PyMuPDF / PaddleOCR → Extracted Text → Chunking
→ BGE Embeddings → ChromaDB → labour_laws
```
Extracted labour-law text is kept separately from user document extraction:
```text
extracted/
├── employment/
└── labour_laws/
```
The ingestion script does not duplicate extraction, OCR, chunking, embedding, or vector-storage logic.
# Automated Legal Discovery
Automated legal discovery checks official legal portals for new or updated material using this workflow:
```text
Discover → Download → Validate → Review → Index
```
Monitored sources include India Code, the Ministry of Labour and Employment, e-Gazette of India, and the Delhi, Maharashtra, and Karnataka Labour Departments.
The system re-checks these portals, downloads new or updated material, validates it before ingestion, and re-indexes approved documents so answers remain grounded in the law currently in force.
# Current Labour Law Sources
The current knowledge base includes:
- Code on Wages, 2019
- Industrial Relations Code, 2020
- Code on Social Security, 2020
- Occupational Safety, Health and Working Conditions Code, 2020
- Central Rules notified in 2026
- Industrial Relations Code (Amendment) Act, 2026
Current knowledge-base size: **8 documents, 1,027 pages, and 3,548 chunks**.
Additional official rules, amendments, notifications, and authoritative labour-law material can be added through the discovery and ingestion workflow.
# ChromaDB Collections
## User Documents
`employment_contracts` contains chunks from user-uploaded employment documents.
## Labour Laws
`labour_laws` contains chunks from developer-managed Indian labour-law sources.
The collections are separated so user documents cannot modify the developer-maintained legal knowledge base.
---
# Project Structure
```text
.
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── auth/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── prompts/
│   │   ├── schemas/
│   │   └── services/
│   ├── data/
│   │   ├── legal/
│   │   │   ├── sources/        # Canonical legal source PDFs (manual + automated)
│   │   │   ├── cleaned/        # Cleaned legal texts
│   │   │   └── registry.json   # Legal ingestion registry & provenance
│   │   ├── documents/
│   │   │   ├── uploads/        # User-uploaded originals
│   │   │   └── cleaned/        # Cleaned user contract/document texts
│   │   └── tmp/
│   │       └── extracted/      # Temporary raw extracted text (auto-deleted on success)
│   ├── scripts/
│   ├── tests/                  # Backend pytest (unit, api, integration, fixtures, manual)
│   ├── chroma_db/
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── tests/e2e/              # Playwright end-to-end tests
│   └── playwright.config.ts
├── test-results/               # Consolidated frontend, playwright, backend & coverage outputs
├── scripts/                    # Frontend i18n translation utilities
├── docs/                       # Research, architecture, UI, backend & database documentation
├── PROJECT_STRUCTURE.md        # Directory layout & data-flow guide
└── README.md
```
# Document Processing & Data Storage
- **Legal sources & cleaned text**: All official Indian labour-law PDFs (bundled, automatically discovered, or manually uploaded) are stored in `backend/data/legal/sources/` with provenance tracked in PostgreSQL and `backend/data/legal/registry.json`. Cleaned legal texts live in `backend/data/legal/cleaned/`.
- **User contracts & documents**: User-uploaded contracts/documents are isolated from legal sources; originals live under `backend/data/documents/uploads/` (and legacy `backend/uploads/`) and cleaned texts live in `backend/data/documents/cleaned/`.
- **Temporary raw extraction (`backend/data/tmp/extracted/`)**: PyMuPDF/PaddleOCR writes raw extracted text here temporarily. Once cleaned text is verified non-empty and chunking/embedding/ChromaDB storage succeeds, the raw temp file is auto-deleted (`KEEP_RAW_EXTRACTED=false` by default). On any failure, the raw temp file is retained for retry/debugging.
# User Document Workflow
```text
Login → Upload Document → PDF Validation → Page-Level Extraction (data/tmp/extracted/)
→ Text Cleaning (data/documents/cleaned/) → Chunking → BGE Embeddings
→ employment_contracts (ChromaDB) → Auto-delete raw temp → Document RAG
```
# Labour Law Knowledge Workflow
```text
Official PDFs (data/legal/sources/) → Page-Level Extraction (data/tmp/extracted/)
→ Text Cleaning (data/legal/cleaned/) → Chunking → BGE Embeddings
→ labour_laws (ChromaDB) → Auto-delete raw temp → Labour Law RAG
```
# Hybrid Workflow
```text
User Question → employment_contracts + labour_laws
→ Hybrid Retrieval → Source-Aware Context → Gemini
→ Compliance Analysis → Risk Assessment → Recommendations
```
# Running Tests
- **Backend (`backend/`)**:
  ```powershell
  .\venv\Scripts\python.exe -m pytest --collect-only -q
  .\venv\Scripts\python.exe -m pytest -q
  ```
- **Frontend (`frontend/`)**:
  ```powershell
  npx playwright test --list
  npx playwright test
  ```
- **Consolidated outputs**: All Playwright reports, failure artifacts, pytest cache, and coverage reports go to root `test-results/`.
---
# Tech Stack
## Frontend
React, TypeScript, Vite, Tailwind CSS
## Backend
FastAPI, SQLAlchemy, PostgreSQL, Alembic, JWT Authentication
## Document Processing
PyMuPDF, PaddleOCR
## AI / RAG
Sentence Transformers, BAAI/bge-base-en-v1.5, ChromaDB, Gemini API
## Testing
Pytest, Playwright
# Prerequisites
- Python 3.11+ — https://www.python.org/downloads/
- Node.js and npm — https://nodejs.org/
- PostgreSQL — https://www.postgresql.org/download/
- A Google Gemini API key
Create a PostgreSQL database, for example `legal_ai`, and remember the username, password, and port.
---
# Installation
## Clone the Repository
```bash
git clone https://github.com/Swayamengle/ai-labour-law-compliance.git
cd ai-labour-law-compliance
```
## Create Virtual Environment
```bash
python -m venv venv
```
Windows PowerShell:
```powershell
venv\Scripts\Activate.ps1
```
Linux / macOS:
```bash
source venv/bin/activate
```
## Install Dependencies
From `backend/`:
```bash
pip install -r requirements.txt
```
## Environment Variables
Create a `.env` file inside the backend directory:
```env
DATABASE_URL=postgresql://username:password@localhost:5432/legal_ai
SECRET_KEY=replace_with_a_long_random_secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
GEMINI_API_KEY=replace_with_your_gemini_api_key
```
Do not commit `.env` or expose API keys publicly.
## Running the Backend
```bash
cd backend
uvicorn app.main:app --reload
```
## API Documentation
After starting the server, Swagger UI is available at `http://127.0.0.1:8000/docs`.
## Running the Frontend
Open a second terminal from the repository root:
```bash
cd frontend
npm install
npm run dev
```
Vite will print the local frontend URL, usually `http://localhost:5173`.
# Developer Labour Law Ingestion
From the backend directory:
```bash
python scripts/ingest_labour_laws.py
```
The workflow reads official PDFs, extracts text or applies OCR, stores extracted legal text separately, chunks it, generates BGE embeddings, and stores them in `labour_laws`.
The exact number of pages and chunks depends on the source documents and processing configuration.
# RAG Testing
## Labour Law RAG
Example: **What does the Code on Wages say about deductions from wages?**
The system retrieves relevant chunks from `labour_laws` and sends the legal context to Gemini.
## Document RAG
Example: **What does my employment contract say about salary deductions?**
The system retrieves relevant chunks from `employment_contracts` for the selected document.
## Hybrid RAG
Example: **My contract allows deductions for absence. Is this compliant with Indian labour law?**
The system retrieves from both collections and provides the contract clause and legal provisions to Gemini for comparison.
---
# Troubleshooting
## 401 Unauthorized
Login again using `/auth/login` and authorize the new JWT token in Swagger.
## OCR Problems
Verify that OCR dependencies are installed correctly and PaddleOCR can initialize successfully.
## Database Connection Error
Ensure PostgreSQL is running, `DATABASE_URL` is correct, the database exists, and credentials are correct.
## Gemini API Error
Verify that `backend/.env` contains a valid `GEMINI_API_KEY`. Do not print or share the actual key.
## ChromaDB Telemetry Messages
`Failed to send telemetry event ...` may appear during ChromaDB operations. If ingestion or retrieval succeeds, it does not necessarily indicate a retrieval failure.
## Frontend Dependency Error
Run `npm install` and then `npm run dev` inside the `frontend` directory.
---
# Development Status
## Foundation
✅ Authentication · ✅ JWT · ✅ PostgreSQL · ✅ SQLAlchemy · ✅ Alembic · ✅ User Model · ✅ Document Model
## Document Processing
✅ PDF Upload · ✅ Digital Extraction · ✅ Scanned OCR · ✅ Page-Level Extraction · ✅ Text Storage · ✅ Chunking · ✅ BGE Embeddings · ✅ ChromaDB Storage
## RAG
✅ Document RAG · ✅ Labour Law RAG · ✅ Hybrid RAG · ✅ Five-Mode Routing · ✅ Source-Aware Context · ✅ Legal Metadata · ✅ PDF Export
## Compliance & Risk Assessment
✅ Clause Analysis · ✅ Nine-Topic Engine · ✅ Gap Detection · ✅ Risk Detection · ✅ Structured Statuses · ✅ Explainable Findings · ✅ Recommendations · ✅ Report Generation
## Labour Law Knowledge Base
✅ Developer-Only Sources · ✅ Separate Extraction · ✅ Ingestion Script · ✅ `labour_laws` Collection · ✅ Four Labour Codes · ✅ 2026 Central Rules · ✅ IR Amendment Act · ✅ Automated Discovery
## Frontend
✅ Login · ✅ Dashboard · ✅ Document Upload · ✅ Legal Q&A · ✅ Compliance Results · ✅ Source References · ✅ Report Download · ✅ Multilingual · ✅ Voice
## Developer Administration
✅ Admin Dashboard · ✅ Labour-Law Management · ✅ Knowledge-Base Management · ✅ Coverage Views · ✅ Support Workflows
## Future Work
⬜ Stabilise Automated Discovery · ⬜ Compliance Score and History · ⬜ Wider Legal Coverage · ⬜ Docker · ⬜ Production Configuration
---
# Project Goal
The goal is to develop an AI-powered system that can understand an employment contract, retrieve relevant Indian labour-law provisions, compare clauses against those provisions, identify compliance gaps and legal risks, explain findings using source material, provide recommendations, generate a structured compliance report, and keep its legal knowledge base updated from official sources.
The core architecture behind this workflow is Hybrid Retrieval-Augmented Generation (Hybrid RAG).
---
# Team
- **Swayam Mengle** — Team Leader
- Prem Bodal
- Dhruti Mehta
- Surendar Nadar
Project guide: **Deepika Patil**, Shah & Anchor Kutchhi Engineering College (SAKEC).
---
# License
This project was developed as a final-year engineering major project for educational purposes.
