# AI Labour Law Compliance

An AI-powered Legal Employment Contract Analyzer that automatically extracts text from digital and scanned employment contracts, stores them for processing, and performs intelligent legal compliance analysis using Retrieval-Augmented Generation (RAG).

The system also maintains a **developer-managed Indian labour-law knowledge base** containing official labour-law documents. These documents are processed separately and stored in a dedicated ChromaDB collection for legal question answering and future Hybrid RAG-based compliance analysis.

> **Project Status:** 🚧 Under Development

---

# Features

## Current Features

- User Authentication (JWT)
- Secure Login System
- PDF Upload
- Digital PDF Text Extraction (PyMuPDF)
- Scanned/Mixed PDF OCR (PaddleOCR)
- Page-level PDF extraction
- Automatic scanned-content detection
- Extracted text storage
- PostgreSQL Database Integration
- SQLAlchemy ORM
- Alembic Database Migrations
- Intelligent Text Chunking
- BGE Sentence Embeddings
- ChromaDB Vector Database
- Semantic Search
- Gemini AI Integration
- Document-based RAG
- Developer-only Labour Law Ingestion
- Separate Labour Law Source Directory
- Separate Labour Law Extraction Directory
- Separate `labour_laws` ChromaDB Collection
- Collection-wide Labour Law Semantic Search
- Labour Law RAG
- Legal Source Metadata in RAG Results
- Swagger API Documentation

---

# Project Architecture

The system currently maintains two separate sources of knowledge:

1. User-uploaded employment documents
2. Developer-maintained Indian labour-law documents

These sources are intentionally kept separate in ChromaDB.

---

# User Employment Documents

Users can upload employment contracts through the normal application workflow.

The documents are processed and stored in the:

```text
employment_contracts

ChromaDB collection.

The retrieval process is document-specific, meaning a question about a user's contract searches the chunks belonging to that document.

User Question
      │
      ▼
Query Embedding
      │
      ▼
User Employment Document
      │
      ▼
employment_contracts
      │
      ▼
Relevant Chunks
      │
      ▼
Gemini
      │
      ▼
Document-Based Answer
Developer-Maintained Labour Law Knowledge Base

Indian labour-law documents are developer-managed.

Normal users cannot upload, modify, or trigger ingestion of documents into the labour-law knowledge base.

Official labour-law PDFs are manually placed inside:

indian_labour_law_sources/

The developer can then run:

python scripts/ingest_labour_laws.py

The ingestion process reuses the existing PDF extraction, OCR, chunking, embedding, and ChromaDB services.

Labour-law documents are stored separately in:

labour_laws

ChromaDB collection.

Developer
    │
    ▼
Official Labour-Law PDFs
    │
    ▼
indian_labour_law_sources/
    │
    ▼
PDF Extraction / OCR
    │
    ▼
extracted/labour_laws/
    │
    ▼
Chunking
    │
    ▼
BGE Embeddings
    │
    ▼
ChromaDB
    │
    ▼
labour_laws

This keeps the developer-maintained legal knowledge base separate from user-uploaded documents.

Labour Law RAG

The system can now answer general Indian labour-law questions using the developer-maintained labour-law knowledge base.

For example:

What does the Code on Wages say about deductions from wages?

The system performs:

Question
    │
    ▼
Query Embedding
    │
    ▼
labour_laws ChromaDB
    │
    ▼
Relevant Legal Chunks
    │
    ▼
Legal Context
    │
    ▼
Gemini
    │
    ▼
Answer + Legal Sources

The retrieved legal sources preserve metadata such as:

Act name
Year
Category
Source PDF
Chunk number
Total chunks
Retrieval distance
Current RAG Components

The project currently has two independent RAG capabilities.

Document RAG
User Question
      │
      ▼
employment_contracts
      │
      ▼
User Document Chunks
      │
      ▼
Gemini
      │
      ▼
Document Answer
Labour Law RAG
User Question
      │
      ▼
labour_laws
      │
      ▼
Labour Law Chunks
      │
      ▼
Gemini
      │
      ▼
Legal Answer + Sources
Upcoming: Hybrid RAG

The next major development stage is Hybrid Retrieval-Augmented Generation (Hybrid RAG).

The goal is to retrieve relevant information from both:

User Employment Document
            +
Indian Labour Law Knowledge Base

For example:

"My employment contract allows a ₹5,000 deduction for absence. Is this compliant with Indian labour law?"

The system should retrieve:

From the user's document

The relevant employment-contract clause.

From the labour-law knowledge base

The relevant Indian labour-law provisions.

Both sources will then be provided to Gemini as separate, clearly identified contexts.

                         User Question
                              │
                 ┌────────────┴────────────┐
                 │                         │
                 ▼                         ▼
          User Document              Labour Laws
                 │                         │
                 ▼                         ▼
      employment_contracts            labour_laws
                 │                         │
                 └────────────┬────────────┘
                              ▼
                       Hybrid Retrieval
                              │
                              ▼
                       Combined Context
                              │
                              ▼
                           Gemini
                              │
                              ▼
                  Compliance / Risk Analysis

This is the core architecture being developed for the compliance-analysis stage.

Compliance & Risk Assessment

After Hybrid RAG is completed, the retrieved employment-contract clauses and relevant labour-law provisions will be used for compliance analysis.

The planned workflow is:

Employment Contract
        │
        ▼
Relevant Contract Clauses
        │
        ├──────────────────────┐
        │                      │
        ▼                      ▼
User Document             Labour Laws
        │                      │
        └──────────┬───────────┘
                   ▼
             Hybrid Context
                   │
                   ▼
                Gemini
                   │
                   ▼
          Compliance Analysis
                   │
          ┌────────┴────────┐
          ▼                 ▼
    Compliance Gap      Legal Risk
          │                 │
          └────────┬────────┘
                   ▼
          AI Recommendation
                   │
                   ▼
          Compliance Report

Planned analysis includes:

Employment clause analysis
Labour-law comparison
Compliance gap detection
Potential legal risk identification
Risk classification
Explainable analysis
AI-generated recommendations
Compliance report generation
Developer Labour Law Ingestion

Labour-law PDFs are not uploaded through the normal user document upload system.

Instead, the developer places official legal PDFs into:

indian_labour_law_sources/

Then runs:

python scripts/ingest_labour_laws.py

The ingestion process reuses the existing document-processing pipeline:

PDF
 │
 ▼
PyMuPDF / PaddleOCR
 │
 ▼
Extracted Text
 │
 ▼
Chunking
 │
 ▼
BGE Embeddings
 │
 ▼
ChromaDB
 │
 ▼
labour_laws

The extracted labour-law text is kept separately from normal user document extraction:

extracted/
│
├── employment/
│
└── labour_laws/

The ingestion script itself does not duplicate extraction, OCR, chunking, embedding, or vector-storage logic.

Current Labour Law Sources

The developer-maintained knowledge base is intended to contain official Indian labour-law documents.

The current knowledge base includes:

Code on Wages, 2019

Additional official labour-law documents will be added to the developer-maintained knowledge base.

Planned sources include:

Industrial Relations Code, 2020
Code on Social Security, 2020
Occupational Safety, Health and Working Conditions Code, 2020

Additional official rules, amendments, notifications, and other authoritative labour-law material may be added later.

The legal source files are developer-managed and are not part of the normal user upload workflow.

ChromaDB Collections

The system currently separates vector data into two collections.

User Documents
employment_contracts

Contains chunks from user-uploaded employment documents.

Labour Laws
labour_laws

Contains chunks from developer-managed Indian labour-law sources.

The two collections are intentionally separated so that user documents cannot modify the developer-maintained legal knowledge base.

Project Structure
backend/
│
├── app/
│   ├── api/
│   │
│   ├── models/
│   │
│   ├── schemas/
│   │
│   ├── services/
│   │   ├── pdf_extractor.py
│   │   ├── ocr_service.py
│   │   ├── chunk_service.py
│   │   ├── embedding_service.py
│   │   ├── query_service.py
│   │   ├── vector_store_service.py
│   │   ├── rag_service.py
│   │   ├── gemini_service.py
│   │   └── labour_law_ingest_service.py
│   │
│   ├── database/
│   │
│   └── core/
│
├── scripts/
│   └── ingest_labour_laws.py
│
├── uploads/
│
├── extracted/
│   ├── employment/
│   └── labour_laws/
│
├── indian_labour_law_sources/
│   └── *.pdf
│
├── chroma_db/
│
├── requirements.txt
│
└── .env
Document Processing Workflow

The PDF extractor uses a page-level extraction strategy.

Digital Page
PDF
 │
 ▼
PyMuPDF
 │
 ▼
Extract Text
Scanned / Image-Heavy Page
PDF
 │
 ▼
PaddleOCR
 │
 ▼
Extract Text

Each page is classified and processed using the appropriate extraction method.

Extracted text from user employment documents is stored under:

backend/extracted/employment/

Labour-law source PDFs are extracted separately under:

backend/extracted/labour_laws/
User Document Workflow
Login
  │
  ▼
Upload Employment Document
  │
  ▼
PDF Validation
  │
  ▼
Page-Level PDF Extraction
  │
  ├───────────────┐
  │               │
  ▼               ▼
Digital Page    Scanned Page
  │               │
  ▼               ▼
PyMuPDF        PaddleOCR
  │               │
  └───────┬───────┘
          ▼
    Extracted Text
          │
          ▼
       Chunking
          │
          ▼
     BGE Embeddings
          │
          ▼
  employment_contracts
          │
          ▼
     Document RAG
Labour Law Knowledge Workflow
Developer
    │
    ▼
Official Labour-Law PDFs
    │
    ▼
indian_labour_law_sources/
    │
    ▼
Developer Ingestion Command
    │
    ▼
PDF Extraction / OCR
    │
    ▼
extracted/labour_laws/
    │
    ▼
Chunking
    │
    ▼
BGE Embeddings
    │
    ▼
labour_laws
    │
    ▼
Labour Law RAG
Planned Hybrid Workflow
                         User Question
                              │
                 ┌────────────┴────────────┐
                 │                         │
                 ▼                         ▼
          User Document              Labour Laws
                 │                         │
                 ▼                         ▼
      employment_contracts            labour_laws
                 │                         │
                 └────────────┬────────────┘
                              ▼
                       Hybrid Retrieval
                              │
                              ▼
                    Source-Aware Context
                              │
                              ▼
                           Gemini
                              │
                              ▼
                    Compliance Analysis
                              │
                              ▼
                       Risk Assessment
                              │
                              ▼
                      Recommendations
Tech Stack
Backend
FastAPI
SQLAlchemy
PostgreSQL
Alembic
JWT Authentication
Document Processing
PyMuPDF
PaddleOCR
AI / RAG
Sentence Transformers
BAAI/bge-base-en-v1.5
ChromaDB
Gemini API
Prerequisites

Install the following software before running the project.

Python

Python 3.11+

Download:

https://www.python.org/downloads/

PostgreSQL

Install PostgreSQL:

https://www.postgresql.org/download/

Create a database.

Example:

legal_ai

Remember your:

Username
Password
Port
Installation

Clone the repository:

git clone <repository-url>

cd <repository>
Create Virtual Environment
python -m venv venv

Activate:

Windows
venv\Scripts\activate
Linux / macOS
source venv/bin/activate
Install Dependencies
pip install -r requirements.txt
Environment Variables

Create a .env file inside the backend directory.

Example:

DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/legal_ai

SECRET_KEY=your_secret_key

ALGORITHM=HS256

ACCESS_TOKEN_EXPIRE_MINUTES=30

GEMINI_API_KEY=your_gemini_api_key

Do not commit .env or expose API keys publicly.

Running the Backend

Navigate to backend:

cd backend

Start the server:

uvicorn app.main:app --reload
API Documentation

After starting the server:

http://127.0.0.1:8000/docs

Swagger UI will be available.

Developer Labour Law Ingestion

From the backend directory:

python scripts/ingest_labour_laws.py

Example output:

Ingested 1 labour-law PDF(s):

Filename                                Document ID    Status              Pages   Chunks
-------------------------------------------------------------------------------------------
The Code on Wages, 2019.pdf              9384001        TEXT_EXTRACTED      29      124

Total PDFs processed: 1
Total pages:          29
Total chunks:         124
PDFs with issues:     0

The exact number of pages and chunks depends on the source documents and current processing configuration.

RAG Testing
Labour Law RAG

A general legal question can be tested without a user document.

Example:

What does the Code on Wages say about deductions from wages?

The system retrieves relevant chunks from:

labour_laws

and sends the retrieved legal context to Gemini.

Document RAG

Document-specific questions use the user's employment document.

Example:

What does my employment contract say about salary deductions?

The system retrieves relevant chunks from:

employment_contracts

for the selected document.

Future Hybrid RAG

Compliance questions will retrieve from both:

employment_contracts
+
labour_laws

Example:

My contract allows deductions for absence.
Is this compliant with Indian labour law?

The retrieved contract clause and relevant labour-law provisions will then be provided to Gemini for comparison.

Troubleshooting
401 Unauthorized

Login again using /auth/login and authorize the new JWT token in Swagger.

OCR Problems

Verify that the OCR dependencies are installed correctly and that PaddleOCR can initialize successfully.

Database Connection Error

Ensure:

PostgreSQL service is running.
DATABASE_URL in .env is correct.
The database exists.
PostgreSQL credentials are correct.
Gemini API Error

Verify that the backend .env contains:

GEMINI_API_KEY=your_gemini_api_key

Do not print or share the actual API key.

ChromaDB Telemetry Messages

During ChromaDB operations, messages such as:

Failed to send telemetry event ...

may appear.

If ingestion or retrieval completes successfully, these messages do not necessarily indicate a failure in ChromaDB retrieval.

Development Status
Foundation

✅ Authentication

✅ JWT

✅ PostgreSQL

✅ SQLAlchemy

✅ Alembic

✅ User Model

✅ Document Model

Document Processing

✅ PDF Upload

✅ Digital PDF Extraction

✅ Scanned PDF OCR

✅ Page-Level Extraction

✅ Extracted Text Storage

✅ Intelligent Chunking

✅ BGE Embeddings

✅ ChromaDB Storage

Document RAG

✅ Query Embeddings

✅ Semantic Search

✅ Document Retrieval

✅ Gemini Integration

✅ Basic Document RAG

Labour Law Knowledge Base

✅ Developer-only source directory

✅ Separate labour-law extraction directory

✅ Labour-law ingestion script

✅ Labour-law ChromaDB collection

✅ Code on Wages, 2019 ingested

✅ Collection-wide labour-law retrieval

✅ Labour-law RAG

✅ Legal source metadata

Hybrid RAG

⬜ User document + labour-law retrieval

⬜ Hybrid context construction

⬜ Source-aware Gemini prompt

⬜ Hybrid compliance analysis

Compliance & Risk Assessment

⬜ Employment clause analysis

⬜ Compliance gap detection

⬜ Legal risk detection

⬜ Risk classification

⬜ AI recommendations

⬜ Compliance report generation

Frontend

⬜ Login

⬜ Dashboard

⬜ Document Upload

⬜ Legal Q&A

⬜ Analysis Results

⬜ Compliance Results

⬜ Risk Results

⬜ Source References

⬜ Report Download

Developer Administration

⬜ Developer Dashboard

⬜ Labour-law document management

⬜ Ingestion status

⬜ Knowledge-base management

Deployment

⬜ Docker

⬜ Production Configuration

⬜ Documentation

Project Goal

The ultimate goal of this project is to develop an AI-powered system that can:

Understand an employment contract.
Retrieve relevant Indian labour-law provisions.
Compare contract clauses against retrieved legal provisions.
Identify potential compliance gaps.
Assess potential legal risks.
Explain the analysis using retrieved source material.
Provide AI-generated recommendations.
Generate a structured compliance report.

The core architecture behind this workflow is Hybrid Retrieval-Augmented Generation (Hybrid RAG).

License

This project was developed as a final-year engineering major project for educational purposes.