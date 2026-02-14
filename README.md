# GenAI Scholarship Verification System (Prototype)

This repository contains an upgraded GenAI prototype for automated scholarship and eligibility verification aligned to Indian college workflows.

## What it does

- Processes student applications in batch.
- NSP-style admin dashboard for official/government-like operations.
- Supports mixed-language (English + Hindi) extraction from common Indian document types.
- Extracts structured fields: income, issuing authority, category, validity date, institution, academic year.
- Applies scholarship eligibility and document validation rules.
- Builds dynamic risk scores (`Low`, `Medium`, `High`) with explicit explanations.
- Detects duplicate/reused and potentially manipulated certificates via semantic similarity patterns.
- Conceptual DigiLocker integration with government verification status and risk adjustment.
- Audit trail logging and per-app PDF-ready report generation.
- Produces structured JSON and CSV outputs for administrative review.

## Project Structure

- `src/` core pipeline
- `data/` sample inputs
- `outputs/` generated results
- `demo/` lightweight front-end prototype
- `demo/results.large.sample.json` large synthetic demo dataset (320 applicants)
- `demo/assets/fake_docs/` fake certificate/marksheet preview images (SVG)
- `reports/` architecture, experiment design, and implementation report

## Quick Start

1. Run batch verification:

`python -m src.main --input data/sample_applications.json --output outputs/results.json --csv outputs/results.csv --audit-log outputs/audit_log.jsonl --pdf-dir outputs/pdf_reports --digilocker-mode mock`

Live DigiLocker mode:
`python -m src.main --input data/sample_applications.json --output outputs/results.json --csv outputs/results.csv --audit-log outputs/audit_log.jsonl --pdf-dir outputs/pdf_reports --digilocker-mode live`

2. Launch demo UI:

`python -m http.server 8080 --directory demo`

Open `http://localhost:8080`.

## Notes

- Input can be either:
  - a direct array of applications, or
  - an object with `applications` and optional `existing_records` for cross-record duplicate checks.
- OCR and LLM are represented through modular interfaces in this prototype.
- PDF export in UI uses browser print flow; backend generates PDF-ready HTML reports in `outputs/pdf_reports`.
- Privacy-by-design controls and scaling roadmap are documented in `reports/Project_Report.md`.

## DigiLocker Live Integration

Set environment variables before running in `--digilocker-mode live`:

- `DIGILOCKER_BASE_URL` (optional if explicit URLs are provided)
- `DIGILOCKER_TOKEN_URL` (e.g. OAuth token endpoint)
- `DIGILOCKER_DOCUMENTS_URL` (documents API endpoint)
- `DIGILOCKER_CLIENT_ID`
- `DIGILOCKER_CLIENT_SECRET`
- `DIGILOCKER_TIMEOUT_SECONDS` (optional, default `12`)
- `DIGILOCKER_FALLBACK_TO_MOCK` (`true` or `false`, default `true`)

Per application payload, include either:
- `digilocker_access_token`, or
- `digilocker_auth_code` (for token exchange)

In live mode, verification source is returned as `digilocker_live_api`.
