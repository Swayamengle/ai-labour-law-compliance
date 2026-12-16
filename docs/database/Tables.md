# Database Tables

---

# Users

Purpose

Store user account information.

Fields

- user_id (PK)
- full_name
- email
- password_hash
- role
- created_at

---

# Contracts

Purpose

Store uploaded employment contracts.

Fields

- contract_id (PK)
- user_id (FK)
- file_name
- document_type
- upload_date
- status

---

# Contract_Clauses

Purpose

Store extracted clauses.

Fields

- clause_id (PK)
- contract_id (FK)
- clause_title
- clause_text
- clause_category

---

# Compliance_Analysis

Purpose

Store AI compliance results.

Fields

- analysis_id (PK)
- contract_id (FK)
- compliance_score
- risk_level
- summary

---

# Legal_References

Purpose

Store labour law references used during analysis.

Fields

- reference_id (PK)
- analysis_id (FK)
- act_name
- section_number
- explanation

---

# Reports

Purpose

Store generated reports.

Fields

- report_id (PK)
- contract_id (FK)
- report_path
- generated_at

---

# Analysis_History

Purpose

Maintain previous analyses.

Fields

- history_id (PK)
- user_id (FK)
- contract_id (FK)
- analysis_date