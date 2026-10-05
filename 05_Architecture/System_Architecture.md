# System Architecture

## Overview

The AI Framework for Predictive Labour Law Compliance and Employment Contract Risk Prevention is designed as a modular web application consisting of four major layers:

1. Presentation Layer
2. Backend Layer
3. AI Processing Layer
4. Data Layer

Each layer is independent, making the system scalable, maintainable, and easy to extend.

---

# High-Level Architecture

                    User
                      │
                      ▼
              React Frontend
                      │
                      ▼
              FastAPI Backend
                      │
      ┌───────────────┼────────────────┐
      │               │                │
      ▼               ▼                ▼
 Authentication  Contract Service  AI Service
      │               │                │
      └───────────────┼────────────────┘
                      ▼
             PostgreSQL Database

---

# Presentation Layer

Responsibilities:

- User Authentication
- Dashboard
- Contract Upload
- Display Analysis Results
- Download Reports

Technology:

- React
- TypeScript
- Tailwind CSS

---

# Backend Layer

Responsibilities:

- Authentication
- API Management
- File Upload
- Business Logic
- Database Communication
- AI Pipeline Integration

Technology:

- FastAPI
- JWT Authentication
- REST API

---

# AI Processing Layer

Responsibilities:

- Process uploaded contracts
- Extract clauses
- Retrieve relevant labour laws
- Perform compliance analysis
- Generate recommendations
- Calculate risk scores
- Generate reports

Technology:

- LangChain
- LangGraph (Future)
- ChromaDB
- LLM
- OCR

---

# Data Layer

Responsibilities:

- Store users
- Store contracts
- Store analysis history
- Store reports
- Store legal references

Technology:

- PostgreSQL