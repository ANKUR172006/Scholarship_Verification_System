# Architecture Design (Prototype)

## Pipeline

1. Document Intake
- Batch upload of application bundles.
- Each bundle includes student profile + document set.

2. OCR and Extraction (Extensible)
- In production: OCR for scanned/photo documents.
- In prototype: text is provided in `extracted_text`.
- Normalization maps extracted values to canonical fields.

3. Validation Engine
- Rule-based checks:
  - scheme thresholds (income, academics)
  - required document presence
  - issue/expiry date validity
- AI-assisted checks (future):
  - policy-grounded reasoning via RAG
  - inconsistency scoring across fields.

4. Duplicate/Reused Document Detection
- Similarity scoring across extracted document text.
- High-similarity pairs are flagged for manual inspection.

5. Decision and Triage
- Risk score calculation.
- Decision labels:
  - `Eligible`
  - `Manual Review`
  - `Rejected`

6. Admin Outputs
- Structured JSON/CSV for review queues and audit logs.
- Front-end dashboard for decision explanation.

## Proposed Production Extensions

- Replace heuristic similarity with embedding-based semantic matching.
- Add multilingual OCR and transliteration support.
- Add configurable policy/rule management UI.
- Integrate with ERP/student information systems and scholarship portals.
