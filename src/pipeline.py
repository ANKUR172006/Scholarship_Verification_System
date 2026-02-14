from typing import Any, Dict, List

from .audit import build_audit_trail
from .digilocker import verify_with_digilocker
from .extraction import extract_structured_fields
from .fraud import (
    certificate_number_duplication_flags,
    income_mismatch_flags,
    manipulated_near_duplicate_flags,
    suspicious_format_flags,
)
from .models import Application, Document, ValidationResult
from .rules import (
    compute_risk_score,
    decide_status,
    llm_style_validation_summary,
    validate_application,
)
from .similarity import detect_duplicate_documents


def normalize_application(raw: Dict[str, Any]) -> Application:
    documents = [
        Document(
            doc_id=str(d.get("doc_id", "")),
            doc_type=str(d.get("doc_type", "")).strip().lower(),
            issue_date=d.get("issue_date"),
            expiry_date=d.get("expiry_date"),
            extracted_text=str(d.get("extracted_text", "")),
            issuing_authority=d.get("issuing_authority"),
        )
        for d in raw.get("documents", [])
    ]
    app = Application(
        application_id=str(raw.get("application_id", "")),
        student_id=str(raw.get("student_id", "")),
        student_name=str(raw.get("student_name", "")),
        scholarship_scheme=str(raw.get("scholarship_scheme", "merit_means")).strip().lower(),
        income_amount=to_float(raw.get("income_amount")),
        category=raw.get("category"),
        domicile_state=raw.get("domicile_state"),
        academic_score=to_float(raw.get("academic_score")),
        institution=raw.get("institution"),
        year=to_int(raw.get("year")),
        upload_time=raw.get("upload_time"),
        documents=documents,
        raw=raw,
    )
    enrich_from_documents(app)
    return app


def to_float(value: Any):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def to_int(value: Any):
    try:
        if value is None or value == "":
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def enrich_from_documents(app: Application) -> None:
    for doc in app.documents:
        fields = extract_structured_fields(doc)
        doc.doc_type = str(fields.get("doc_type") or doc.doc_type)
        doc.language_hint = str(fields.get("language_hint") or "")
        doc.structured_fields = fields
        if not doc.issuing_authority and fields.get("issuing_authority"):
            doc.issuing_authority = str(fields["issuing_authority"])
        if not doc.expiry_date and fields.get("validity_date"):
            doc.expiry_date = str(fields["validity_date"])

    if app.income_amount is None:
        for doc in app.documents:
            income = doc.structured_fields.get("income_amount")
            if income is not None:
                app.income_amount = float(income)
                break
    if not app.category:
        for doc in app.documents:
            cat = doc.structured_fields.get("category")
            if cat:
                app.category = str(cat)
                break
    if not app.institution:
        for doc in app.documents:
            inst = doc.structured_fields.get("institution")
            if inst:
                app.institution = str(inst)
                break
    if app.year is None:
        for doc in app.documents:
            year = doc.structured_fields.get("academic_year")
            if year:
                app.year = int(year)
                break


def process_batch(
    payload: List[Dict[str, Any]],
    existing_records_payload: List[Dict[str, Any]] | None = None,
    digilocker_mode: str = "auto",
) -> List[ValidationResult]:
    apps = [normalize_application(x) for x in payload]
    existing_records = [normalize_application(x) for x in (existing_records_payload or [])]
    duplicate_signals = detect_duplicate_documents(apps, existing_records=existing_records)
    cert_registry: Dict[str, List[str]] = {}
    for app in existing_records + apps:
        for doc in app.documents:
            cert = doc.structured_fields.get("certificate_number")
            if cert:
                cert_registry.setdefault(str(cert).lower(), []).append(app.application_id)
    results: List[ValidationResult] = []

    for app in apps:
        eligibility_flags, document_flags, missing_fields = validate_application(app)
        dup = duplicate_signals.get(app.application_id, {"flags": [], "max_similarity": 0.0})
        duplicate_flags = list(dup.get("flags", []))
        similarity_score = float(dup.get("max_similarity", 0.0))
        digilocker_result = verify_with_digilocker(app, mode=digilocker_mode)
        document_flags.extend(digilocker_result.get("flags", []))
        fraud_flags = (
            suspicious_format_flags(app)
            + income_mismatch_flags(app)
            + manipulated_near_duplicate_flags(app)
            + certificate_number_duplication_flags(app, cert_registry)
        )
        risk_score, risk_level, risk_explanations = compute_risk_score(
            eligibility_flags,
            document_flags,
            duplicate_flags,
            fraud_flags,
            missing_fields,
            bool(digilocker_result.get("government_verified", False)),
        )
        status = decide_status(eligibility_flags, document_flags, risk_score)
        llm_validation = llm_style_validation_summary(
            app, status, eligibility_flags, document_flags + duplicate_flags + fraud_flags
        )
        audit_trail = build_audit_trail(
            application_id=app.application_id,
            verification_source=str(digilocker_result.get("verification_source", "uploaded_only")),
            risk_score=risk_score,
            status=status,
            upload_time=app.upload_time,
        )
        results.append(
            ValidationResult(
                application_id=app.application_id,
                student_id=app.student_id,
                student_name=app.student_name,
                scholarship_scheme=app.scholarship_scheme,
                status=status,
                risk_score=risk_score,
                risk_level=risk_level,
                risk_explanations=risk_explanations,
                eligibility_flags=eligibility_flags,
                document_flags=document_flags,
                duplicate_flags=duplicate_flags,
                fraud_flags=fraud_flags,
                similarity_score=round(similarity_score, 2),
                digilocker_status=str(digilocker_result.get("status", "Not Linked")),
                government_verified=bool(digilocker_result.get("government_verified", False)),
                llm_validation=llm_validation,
                audit_trail=audit_trail,
                extracted_summary={
                    "income_amount": app.income_amount,
                    "category": app.category,
                    "domicile_state": app.domicile_state,
                    "academic_score": app.academic_score,
                    "institution": app.institution,
                    "year": app.year,
                    "document_count": len(app.documents),
                    "languages_detected": sorted(
                        {
                            d.language_hint
                            for d in app.documents
                            if d.language_hint is not None and d.language_hint != ""
                        }
                    ),
                    "issuing_authorities": sorted(
                        {d.issuing_authority for d in app.documents if d.issuing_authority}
                    ),
                    "certificate_numbers": sorted(
                        {
                            str(d.structured_fields.get("certificate_number"))
                            for d in app.documents
                            if d.structured_fields.get("certificate_number")
                        }
                    ),
                },
            )
        )
    return results
