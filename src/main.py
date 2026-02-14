import argparse
from dataclasses import asdict
from typing import List

from .exports import generate_pdf_ready_html_reports, write_audit_log
from .pipeline import process_batch
from .utils import dump_csv, dump_json, load_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="GenAI Scholarship Verification prototype")
    parser.add_argument("--input", required=True, help="Path to input JSON file")
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    parser.add_argument("--csv", required=False, help="Optional output CSV path")
    parser.add_argument(
        "--audit-log", required=False, default="outputs/audit_log.txt", help="Audit log output path"
    )
    parser.add_argument(
        "--pdf-dir",
        required=False,
        default="outputs/pdf_reports",
        help="Directory for per-app PDF-ready HTML reports",
    )
    parser.add_argument(
        "--digilocker-mode",
        required=False,
        default="auto",
        choices=["auto", "mock", "live"],
        help="DigiLocker integration mode",
    )
    return parser


def to_csv_rows(results) -> List[dict]:
    rows = []
    for r in results:
        rows.append(
            {
                "application_id": r.application_id,
                "student_id": r.student_id,
                "student_name": r.student_name,
                "scheme": r.scholarship_scheme,
                "status": r.status,
                "risk_score": r.risk_score,
                "risk_level": r.risk_level,
                "risk_explanations": " | ".join(r.risk_explanations),
                "category": r.extracted_summary.get("category"),
                "income_amount": r.extracted_summary.get("income_amount"),
                "verification_status": r.digilocker_status,
                "government_verified": r.government_verified,
                "eligibility_flags": " | ".join(r.eligibility_flags),
                "document_flags": " | ".join(r.document_flags),
                "duplicate_flags": " | ".join(r.duplicate_flags),
                "fraud_flags": " | ".join(r.fraud_flags),
            }
        )
    return rows


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    payload = load_json(args.input)
    if isinstance(payload, dict):
        applications = payload.get("applications", [])
        existing_records = payload.get("existing_records", [])
    else:
        applications = payload
        existing_records = []
    results = process_batch(
        applications,
        existing_records_payload=existing_records,
        digilocker_mode=args.digilocker_mode,
    )
    serializable = [asdict(x) for x in results]
    dump_json(args.output, serializable)
    if args.csv:
        dump_csv(args.csv, to_csv_rows(results))
    write_audit_log(args.audit_log, results)
    generate_pdf_ready_html_reports(args.pdf_dir, results)
    print(f"Processed {len(results)} applications")
    print(f"JSON output: {args.output}")
    if args.csv:
        print(f"CSV output: {args.csv}")
    print(f"Audit log: {args.audit_log}")
    print(f"PDF-ready reports: {args.pdf_dir}")
    print(f"DigiLocker mode: {args.digilocker_mode}")


if __name__ == "__main__":
    main()
