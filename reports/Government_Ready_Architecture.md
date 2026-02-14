# Government-Ready Architecture Output

## 1. Backend Flow

1. Batch upload ingestion
- Input: applicant profile + OCR text/doc metadata + optional DigiLocker-linked docs.

2. OCR/LLM extraction layer (prototype abstraction)
- Detects language (`english`, `hindi`, `mixed_en_hi`).
- Extracts: category, income, issuing authority, validity, institution, academic year, certificate number.

3. Validation layer
- Rule checks:
  - income threshold
  - category eligibility
  - academic percentage
  - domicile and mandatory document checks
  - authority and expiry checks

4. Fraud layer
- Semantic duplicate checks (sequence + token similarity).
- Certificate number duplication checks.
- Suspicious formatting checks and tamper signals.

5. DigiLocker trust layer (conceptual)
- Authenticate, fetch linked docs, compare with uploaded docs.
- Mark `Government Verified` when confidence threshold is met.
- Reduce risk score when verification succeeds.

6. Decision + explainability layer
- Returns: `Eligible`, `Not Eligible`, `Needs Review`.
- Produces risk score (0-100), risk level, and explanation bullets.

7. Output layer
- JSON + ERP-ready CSV + audit log (JSONL).
- Per-app PDF-ready HTML reports for official records.

## 2. API Structure (Suggested)

- `POST /api/v1/applications/batch`
  - Upload batch and receive processing job id.
- `GET /api/v1/applications/{application_id}/result`
  - Risk score, status, extracted fields, fraud signals, DigiLocker status.
- `POST /api/v1/digilocker/verify`
  - Trigger linked verification check.
- `POST /api/v1/applications/{application_id}/action`
  - Admin actions (`APPROVE`, `SEND_FOR_REVIEW`).
- `GET /api/v1/exports/csv`
  - Filtered ERP export.
- `GET /api/v1/reports/{application_id}/pdf`
  - Applicant report artifact.
- `GET /api/v1/audit`
  - Audit trail search and retrieval.

## 3. Security Handling

- Role-based access:
  - Admin reviewer, auditor, operator roles.
- Data protection:
  - Encryption in transit (TLS) and at rest.
  - Hash-based integrity checks for uploaded documents.
- Event integrity:
  - Immutable append-only audit trail stream.
- Abuse prevention:
  - API rate limiting + token-based auth.

## 4. Privacy Compliance

- Data minimization: persist only required verification fields.
- Purpose limitation: scholarship verification only.
- Retention policy: auto-delete raw files after policy window.
- Consent + traceability: maintain source (`uploaded_only` vs `digilocker+uploaded`).
- Compliance readiness: maps to Indian government educational workflow controls.

## 5. Differentiator

The system combines:
- NSP-style familiar UI for government officers,
- DigiLocker-backed trust validation,
- explainable AI risk scoring with explicit reasons,

which makes it immediately usable for public-sector operators while remaining scalable across institutions via standardized APIs and audit-compliant outputs.
