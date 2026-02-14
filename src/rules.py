from datetime import date
from typing import Dict, List, Tuple

from .models import Application
from .utils import parse_date

SCHEME_RULES: Dict[str, Dict[str, float]] = {
    "merit_means": {"max_income": 250000.0, "min_score": 75.0},
    "post_matric": {"max_income": 300000.0, "min_score": 60.0},
}

SCHEME_ALLOWED_CATEGORIES: Dict[str, List[str]] = {
    "merit_means": ["SC", "ST", "OBC", "EWS", "GENERAL"],
    "post_matric": ["SC", "ST", "OBC", "EWS"],
}

REQUIRED_DOCS: Dict[str, List[str]] = {
    "merit_means": ["income_certificate", "marksheet", "domicile_certificate"],
    "post_matric": ["income_certificate", "marksheet", "category_certificate"],
}

VALID_AUTHORITIES = {
    "income_certificate": ["tahsildar", "tehsildar", "revenue", "sdm", "district magistrate"],
    "category_certificate": ["tahsildar", "tehsildar", "sdm", "district magistrate"],
    "domicile_certificate": ["district magistrate", "revenue", "sdo", "tehsildar"],
    "marksheet": ["board", "university", "college"],
}


def validate_application(app: Application) -> Tuple[List[str], List[str], List[str]]:
    eligibility_flags: List[str] = []
    document_flags: List[str] = []
    missing_fields: List[str] = []
    scheme = app.scholarship_scheme if app.scholarship_scheme in SCHEME_RULES else "merit_means"
    rules = SCHEME_RULES[scheme]

    if app.income_amount is None:
        missing_fields.append("income_amount")
        eligibility_flags.append("Income amount missing")
    elif app.income_amount > rules["max_income"]:
        eligibility_flags.append(
            f"Income exceeds scheme limit ({app.income_amount} > {rules['max_income']})"
        )

    if app.academic_score is None:
        missing_fields.append("academic_score")
        eligibility_flags.append("Academic score missing")
    elif app.academic_score < rules["min_score"]:
        eligibility_flags.append(
            f"Academic score below minimum ({app.academic_score} < {rules['min_score']})"
        )

    if not app.category:
        missing_fields.append("category")
        eligibility_flags.append("Category not provided")
    elif app.category.upper() not in SCHEME_ALLOWED_CATEGORIES.get(scheme, []):
        eligibility_flags.append(
            f"Category {app.category} not allowed for scheme {scheme}"
        )
    if not app.domicile_state:
        missing_fields.append("domicile_state")
        eligibility_flags.append("Domicile state not provided")

    doc_types = {d.doc_type for d in app.documents}
    for req in REQUIRED_DOCS.get(scheme, REQUIRED_DOCS["merit_means"]):
        if req not in doc_types:
            document_flags.append(f"Missing required document: {req}")

    today = date.today()
    for doc in app.documents:
        if not doc.issue_date:
            document_flags.append(f"{doc.doc_id}: issue date missing")
        issue = parse_date(doc.issue_date)
        if issue and issue > today:
            document_flags.append(f"{doc.doc_id}: issue date is in the future")
        if doc.expiry_date:
            expiry = parse_date(doc.expiry_date)
            if expiry and expiry < today:
                document_flags.append(f"{doc.doc_id}: document expired on {doc.expiry_date}")
        authority = (doc.issuing_authority or "").lower()
        if doc.doc_type in VALID_AUTHORITIES and authority:
            valid = any(x in authority for x in VALID_AUTHORITIES[doc.doc_type])
            if not valid:
                document_flags.append(
                    f"{doc.doc_id}: issuing authority not in expected government format"
                )
        if doc.doc_type in VALID_AUTHORITIES and not authority:
            document_flags.append(f"{doc.doc_id}: issuing authority missing")

    return eligibility_flags, document_flags, missing_fields


def compute_risk_score(
    eligibility_flags: List[str],
    document_flags: List[str],
    duplicate_flags: List[str],
    fraud_flags: List[str],
    missing_fields: List[str],
    digilocker_verified: bool,
) -> Tuple[int, str, List[str]]:
    score = 0
    explanations: List[str] = []

    if missing_fields:
        points = min(25, len(missing_fields) * 6)
        score += points
        explanations.append(f"+{points} missing mandatory fields: {', '.join(missing_fields)}")

    expired = [x for x in document_flags if "expired" in x.lower()]
    if expired:
        points = min(30, len(expired) * 12)
        score += points
        explanations.append(f"+{points} expired certificates found ({len(expired)})")

    hard_eligibility = [
        x
        for x in eligibility_flags
        if "exceeds scheme limit" in x.lower()
        or "below minimum" in x.lower()
        or "not allowed for scheme" in x.lower()
    ]
    if hard_eligibility:
        points = min(35, len(hard_eligibility) * 18)
        score += points
        explanations.append(f"+{points} eligibility policy violations")

    if duplicate_flags:
        points = min(30, len(duplicate_flags) * 10)
        score += points
        explanations.append(f"+{points} duplicate/reused document signals")

    if fraud_flags:
        points = min(30, len(fraud_flags) * 10)
        score += points
        explanations.append(f"+{points} suspicious formatting/manipulation patterns")

    if digilocker_verified:
        score = max(0, score - 15)
        explanations.append("-15 reduced risk due to DigiLocker government verification")

    risk_score = min(score, 100)
    risk_level = "Low" if risk_score < 30 else ("Medium" if risk_score < 60 else "High")
    if not explanations:
        explanations.append("No material risk indicators found.")
    return risk_score, risk_level, explanations


def decide_status(eligibility_flags: List[str], document_flags: List[str], risk_score: int) -> str:
    hard_fail = any("exceeds scheme limit" in x.lower() for x in eligibility_flags) or any(
        "below minimum" in x.lower() for x in eligibility_flags
    ) or any("not allowed for scheme" in x.lower() for x in eligibility_flags)
    if hard_fail:
        return "Not Eligible"
    if risk_score >= 35 or eligibility_flags or document_flags:
        return "Needs Review"
    return "Eligible"


def llm_style_validation_summary(
    app: Application, status: str, eligibility_flags: List[str], document_flags: List[str]
) -> Dict[str, object]:
    policy_trace = [
        f"Income check: declared={app.income_amount}",
        f"Category check: {app.category}",
        f"Academic check: score={app.academic_score}",
    ]
    return {
        "label": status,
        "policy_trace": policy_trace,
        "explanation": (
            "Rule evaluation completed with AI-assisted interpretation of extracted fields."
            if status != "Eligible"
            else "All mandatory policy checks passed with no major anomalies."
        ),
        "blocking_reasons": eligibility_flags,
        "review_reasons": document_flags,
    }
