# Project Report: GenAI Scholarship Verification System

## 1. Problem Alignment

This prototype addresses manual scholarship and eligibility verification for Indian colleges:
- High document volume (income, category, domicile, marksheets).
- Delays and errors from manual checks.
- Need to flag missing, inconsistent, expired, and suspicious submissions.

## 2. Prototype Scope

Implemented capabilities:
- Batch ingestion of student application records with document metadata/text.
- OCR/LLM pipeline abstraction via normalized extraction layer.
- Eligibility validation for scheme rules (income caps, academic minimums).
- Document checks (required documents, expiry, basic temporal consistency).
- Duplicate/reused document detection using text similarity approximation.
- Structured JSON/CSV outputs for admin review queues.
- Lightweight demo dashboard to inspect decisions and flags.

## 3. System Architecture

1. Input Layer
- Receives application JSON (represents uploaded document bundles).

2. Extraction and Normalization Layer
- Normalizes fields into a canonical schema:
  - `income_amount`, `category`, `domicile_state`, `academic_score`, `year`, `institution`
  - per-document: `doc_type`, `issue_date`, `expiry_date`, `extracted_text`

3. Validation and Risk Layer
- Rule engine:
  - scheme-specific thresholds
  - required document sets
  - date checks and missing field checks
- Duplicate detector:
  - semantic text similarity proxy (SequenceMatcher in prototype)

4. Decision Layer
- `Eligible`, `Manual Review`, `Rejected`
- Risk score (0-100) based on flag severity/volume.

5. Output Layer
- Admin-consumable JSON and CSV summaries.

## 4. Privacy and Data Protection

Prototype includes policy-ready controls:
- Data minimization by storing only essential extracted fields for review.
- Separation of raw docs from processed metadata.
- Retention policy hooks for auto-delete of uploaded documents.
- Role-based access readiness for admin review queues.

## 5. Scaling Roadmap

- Replace placeholder OCR with multilingual OCR pipeline (English + Indian regional languages).
- Add RAG over scholarship policy corpus for explainable rule traces.
- Integrate with institutional ERP and government scholarship portals.
- Add model monitoring for extraction drift and policy-change alerts.

## 6. Limitations (Prototype)

- Uses synthetic/sample data only.
- Similarity-based duplication is heuristic.
- Rule coverage is partial and should be expanded per institution/scheme.

## 7. Outcome

This repository provides an end-to-end functional prototype and demo framework aligned to the PDF concept note and suitable for implementation extension.
