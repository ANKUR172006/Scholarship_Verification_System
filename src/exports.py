from pathlib import Path
import json
from typing import Iterable

from .models import ValidationResult


def write_audit_log(path: str, results: Iterable[ValidationResult]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        for result in results:
            for event in result.audit_trail:
                f.write(json.dumps(event, ensure_ascii=True) + "\n")


def generate_pdf_ready_html_reports(output_dir: str, results: Iterable[ValidationResult]) -> None:
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    for r in results:
        html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>Scholarship Verification Report - {r.application_id}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 20px; color: #1b1b1b; }}
    h1 {{ color: #0B3D91; margin-bottom: 6px; }}
    .chip {{ display: inline-block; border: 1px solid #ccc; padding: 4px 8px; margin-right: 6px; border-radius: 4px; }}
    .row {{ margin: 8px 0; }}
    ul {{ margin-top: 2px; }}
  </style>
</head>
<body>
  <h1>Applicant Verification Report</h1>
  <div class="row"><strong>Application ID:</strong> {r.application_id}</div>
  <div class="row"><strong>Student:</strong> {r.student_name} ({r.student_id})</div>
  <div class="row"><strong>Decision:</strong> {r.status}</div>
  <div class="row"><strong>Risk Score:</strong> {r.risk_score} ({r.risk_level})</div>
  <div class="row"><strong>DigiLocker:</strong> {r.digilocker_status}</div>
  <div class="row"><strong>Government Verified:</strong> {r.government_verified}</div>
  <div class="row"><strong>Extracted Summary:</strong> {r.extracted_summary}</div>
  <div class="row"><strong>Risk Explanation</strong><ul>{''.join(f'<li>{x}</li>' for x in r.risk_explanations)}</ul></div>
  <div class="row"><strong>Fraud/Duplicate Flags</strong><ul>{''.join(f'<li>{x}</li>' for x in (r.duplicate_flags + r.fraud_flags))}</ul></div>
  <div class="row"><strong>Audit Timestamp:</strong> {r.audit_trail[-1].get('timestamp') if r.audit_trail else ''}</div>
</body>
</html>"""
        with open(target_dir / f"{r.application_id}.html", "w", encoding="utf-8") as f:
            f.write(html)
