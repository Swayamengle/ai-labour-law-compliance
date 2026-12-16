# API Design

## Authentication

POST /api/auth/register

POST /api/auth/login

GET /api/auth/profile

PUT /api/auth/profile

---

## Contracts

POST /api/contracts/upload

GET /api/contracts

GET /api/contracts/{id}

DELETE /api/contracts/{id}

---

## AI Analysis

POST /api/analysis/start

GET /api/analysis/{id}

GET /api/analysis/history

---

## Reports

GET /api/reports/{id}

GET /api/reports/download/{id}

DELETE /api/reports/{id}