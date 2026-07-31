# AI Labour Law Compliance Project

## Project Title

AI Framework for Predictive Labour Law Compliance and Employment Contract Risk Prevention

---

# Objective

Build a production-quality AI-powered LegalTech platform that analyzes Indian employment contracts, detects labour law compliance issues, predicts legal risks, and generates explainable compliance reports using Retrieval-Augmented Generation (RAG).

This project is intended to be a final-year engineering project and should follow professional software engineering practices.

---

# Jurisdiction

IMPORTANT:

This project is strictly based on Indian labour and employment laws.

Do NOT use:

- United States labour laws
- United Kingdom employment laws
- European Union regulations
- Australian employment laws
- Canadian employment laws
- Any foreign legal framework

Unless explicitly requested.

Whenever legal references are required, prioritize applicable Indian legislation.

---

# Tech Stack

## Frontend

- React
- TypeScript
- Tailwind CSS

## Backend

- FastAPI
- PostgreSQL
- SQLAlchemy ORM
- Alembic

## AI

- LangChain
- ChromaDB
- PyMuPDF
- PaddleOCR

---

# Architecture Rules

Always understand the existing architecture before making changes.

Prefer extending the existing architecture rather than creating a new one.

Keep the backend modular.

Use clear separation between:

- API
- Services
- Models
- Schemas
- Database
- AI pipeline
- Utilities

Never introduce duplicate implementations.

---

# Coding Standards

Write production-quality code.

Use descriptive names.

Keep functions focused.

Use Python type hints where appropriate.

Avoid unnecessary comments.

Do not generate placeholder code unless requested.

---

# File Modifications

Before editing:

1. Read the relevant files.
2. Explain the implementation plan.
3. Wait for approval when making significant changes.

For small files, prefer replacing the entire file instead of partial snippets.

Do not modify unrelated files.

Never remove existing functionality without approval.

---

# Database Rules

Use SQLAlchemy ORM.

Use Alembic for schema migrations.

Do not manually modify existing migration history.

Never generate destructive migrations unless explicitly requested.

---

# AI Pipeline

The AI pipeline should follow this general flow:

Document Upload

↓

PDF Text Extraction

↓

OCR (if required)

↓

Text Cleaning

↓

Chunking

↓

Embedding Generation

↓

ChromaDB Storage

↓

Retrieval-Augmented Generation (RAG)

↓

Indian Labour Law Analysis

↓

Risk Detection

↓

Compliance Report Generation

---

# Supported Documents

- Employment Contracts
- Appointment Letters
- Offer Letters

Future support may include:

- HR Policies
- NDAs
- Service Agreements

---

# Project Workflow

Before implementing any feature:

1. Inspect the repository.
2. Understand existing code.
3. Explain the implementation plan.
4. Make focused changes.
5. Verify imports and dependencies.
6. Ensure existing functionality continues to work.

---

# Git Workflow

Keep commits small and meaningful.

Never perform destructive Git operations.

Do not rewrite Git history unless explicitly instructed.

---

# AI Behaviour

Always prioritize correctness over speed.

If requirements are unclear, ask questions instead of making assumptions.

Never invent project requirements.

Never assume legal rules that are not part of Indian labour law.

Always preserve the existing project architecture.

When suggesting improvements, explain why they are beneficial.
