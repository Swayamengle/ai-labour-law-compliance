# AI Labour Law Compliance

An AI-powered Legal Employment Contract Analyzer that automatically extracts text from digital and scanned employment contracts, stores them for processing, and performs intelligent legal compliance analysis using Retrieval-Augmented Generation (RAG).

> **Project Status:** 🚧 Under Development

---

# Features

## Current Features

- User Authentication (JWT)
- Secure Login System
- PDF Upload
- Digital PDF Text Extraction (PyMuPDF)
- Scanned PDF OCR (Tesseract OCR)
- Automatic OCR Fallback
- PostgreSQL Database Integration
- Swagger API Documentation

---

# Upcoming Features

- Text Cleaning
- Intelligent Text Chunking
- Embedding Generation
- ChromaDB Vector Database
- Semantic Search
- Gemini AI Integration
- Labour Law Compliance Checking
- Risk Detection
- Clause Classification
- AI Generated Compliance Report

---

# Tech Stack

### Backend

- FastAPI
- SQLAlchemy
- PostgreSQL
- Alembic

### OCR

- PyMuPDF
- Tesseract OCR
- pytesseract
- Pillow

### AI (Upcoming)

- LangChain
- ChromaDB
- Gemini API
- Sentence Embeddings

---

# Project Structure

```
backend/
│
├── app/
│   ├── api/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   ├── database/
│   └── core/
│
├── uploads/
├── extracted/
├── requirements.txt
└── .env
```

---

# Prerequisites

Install the following software before running the project.

## Python

Python 3.11+

Download:

https://www.python.org/downloads/

---

## PostgreSQL

Install PostgreSQL

https://www.postgresql.org/download/

Create a database.

Example:

```
legal_ai
```

Remember your:

- Username
- Password
- Port

---

## Tesseract OCR

Install Tesseract OCR (Windows)

https://github.com/UB-Mannheim/tesseract/wiki

Default installation path:

```
C:\Program Files\Tesseract-OCR\tesseract.exe
```

---

# Installation

Clone the repository

```bash
git clone <repository-url>

cd <repository>
```

---

Create Virtual Environment

```bash
python -m venv venv
```

Activate

Windows

```bash
venv\Scripts\activate
```

Linux / macOS

```bash
source venv/bin/activate
```

---

Install Dependencies

```bash
pip install -r requirements.txt
```

---

# Environment Variables

Create a `.env` file inside the **backend** directory.

Example:

```env
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/legal_ai

SECRET_KEY=your_secret_key

ALGORITHM=HS256

ACCESS_TOKEN_EXPIRE_MINUTES=30

TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe

OCR_DPI=300

OCR_LANG=eng
```

---

# Running the Backend

Navigate to backend

```bash
cd backend
```

Start the server

```bash
uvicorn app.main:app --reload
```

---

# API Documentation

After starting the server

Open

```
http://127.0.0.1:8000/docs
```

Swagger UI will be available.

---

# OCR Workflow

Digital PDF

```
PDF
    │
    ▼
PyMuPDF
    │
    ▼
Extract Text
```

Scanned PDF

```
PDF
    │
    ▼
Tesseract OCR
    │
    ▼
Extract Text
```

Both workflows automatically save the extracted text inside

```
backend/extracted/
```

---

# Current Workflow

```
Login
      │
      ▼
Upload PDF
      │
      ▼
Digital PDF?
      │
 ┌────┴─────┐
 │          │
Yes        No
 │          │
 ▼          ▼
PyMuPDF   Tesseract OCR
 │          │
 └────┬─────┘
      ▼
Extract Text
      ▼
Store in Database
```

---

# Future AI Pipeline

```
Extract Text
      │
      ▼
Text Cleaning
      ▼
Chunking
      ▼
Embeddings
      ▼
ChromaDB
      ▼
Retriever
      ▼
Gemini AI
      ▼
Legal Analysis
```

---

# Troubleshooting

## 401 Unauthorized

Login again using `/auth/login` and authorize the new JWT token in Swagger.

---

## Tesseract Not Found

Verify Tesseract is installed.

Default location:

```
C:\Program Files\Tesseract-OCR\tesseract.exe
```

Set the `TESSERACT_CMD` environment variable if required.

---

## Database Connection Error

Ensure:

- PostgreSQL service is running.
- `DATABASE_URL` in `.env` is correct.
- The database exists.

---

# Development Status

✅ Authentication

✅ JWT

✅ PostgreSQL

✅ PDF Upload

✅ Digital PDF Extraction

✅ Scanned PDF OCR

⬜ Text Cleaning

⬜ Chunking

⬜ Embeddings

⬜ ChromaDB

⬜ Semantic Search

⬜ Gemini AI

⬜ Labour Law Compliance Analysis

---

# License

This project was developed as a final-year engineering major project for educational purposes.