# AI System Architecture

## AI Workflow

Employment Contract
        │
        ▼
Document Processing Service
        │
        ▼
Text Extraction Service
        │
        ▼
Document Validation Service
        │
        ▼
Clause Identification Service
        │
        ▼
Legal Knowledge Retrieval Service (RAG)
        │
        ▼
Compliance Analysis Service
        │
        ▼
Risk Assessment Service
        │
        ▼
Recommendation Generation Service
        │
        ▼
Report Generation Service
        │
        ▼
Store Analysis Results

---

# Module Responsibilities

## 1. Document Processing Service

Purpose:

- Accept uploaded PDF
- Validate file
- Detect document type

Output:

Validated contract document

---

## 2. Text Extraction Service

Purpose:

- Extract text from digital PDFs
- Use OCR only for scanned documents

Output:

Clean text

---

## 3. Document Validation Service

Purpose:

- Remove noise
- Normalize formatting
- Prepare text for AI processing

Output:

Structured document text

---

## 4. Clause Identification Service

Purpose:

Identify important employment clauses such as:

- Salary
- Working Hours
- Leave Policy
- Probation
- Termination
- Confidentiality
- Notice Period

Output:

Structured clause list

---

## 5. Legal Knowledge Retrieval Service

Purpose:

Retrieve relevant Indian labour law sections using RAG.

Output:

Relevant legal references

---

## 6. Compliance Analysis Service

Purpose:

Compare contract clauses with retrieved labour laws.

Output:

Compliance findings

---

## 7. Risk Assessment Service

Purpose:

Assign a risk level based on detected compliance issues.

Risk Levels:

- Low
- Medium
- High

Output:

Risk score

---

## 8. Recommendation Generation Service

Purpose:

Generate human-readable suggestions for improving compliance.

Output:

Recommendations

---

## 9. Report Generation Service

Purpose:

Generate a professional downloadable PDF report.

Output:

Compliance Report