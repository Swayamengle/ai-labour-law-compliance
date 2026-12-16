# Backend Architecture

## Technology Stack

- FastAPI
- PostgreSQL
- SQLAlchemy ORM
- JWT Authentication
- Pydantic
- Alembic (Database Migrations)

---

# Architecture Overview

                React Frontend
                       │
                 HTTP REST API
                       │
                FastAPI Backend
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
   Authentication  Contract API   AI Analysis API
        │              │              │
        └──────────────┼──────────────┘
                       ▼
                  Database Layer
                       │
                       ▼
                  PostgreSQL

---

# Backend Modules

1. Authentication Module
2. User Module
3. Contract Module
4. AI Analysis Module
5. Report Module
6. Database Module

---

# Responsibilities

Authentication Module

- Register users
- Login
- JWT Token Generation
- Authorization

---

User Module

- Profile
- Update Profile
- View Analysis History

---

Contract Module

- Upload Contract
- Store Contract
- Fetch Contract
- Delete Contract

---

AI Analysis Module

- Receive Contract
- Send to AI Engine
- Store Results
- Return Analysis

---

Report Module

- Generate PDF
- Download Report
- View Previous Reports

---

Database Module

- CRUD Operations
- Transactions
- Connection Management