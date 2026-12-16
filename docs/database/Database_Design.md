# Database Design

## Database

PostgreSQL

---

# Overview

The database stores user information, uploaded contracts, AI analysis results, compliance reports, legal references, and analysis history.

The system follows a relational database model.

---

# Database Tables

1. Users
2. Contracts
3. Contract_Clauses
4. Compliance_Analysis
5. Legal_References
6. Reports
7. Analysis_History

---

# Entity Relationship

User
│
├── Contracts
│      │
│      ├── Contract Clauses
│      │
│      ├── Compliance Analysis
│      │
│      ├── Legal References
│      │
│      └── Reports
│
└── Analysis History