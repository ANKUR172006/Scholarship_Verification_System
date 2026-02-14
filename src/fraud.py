import re
from typing import List

from .models import Application
from .similarity import text_similarity


def suspicious_format_flags(app: Application) -> List[str]:
    flags: List[str] = []
    for doc in app.documents:
        text = doc.extracted_text or ""
        if re.search(r"([!@#$%^&*_=+])\1{3,}", text):
            flags.append(f"{doc.doc_id}: excessive repeated symbols suggest tampering")
        if re.search(r"(xxxx|000000|111111|lorem ipsum)", text, re.IGNORECASE):
            flags.append(f"{doc.doc_id}: placeholder-like content detected")
        if len(text.strip()) < 30:
            flags.append(f"{doc.doc_id}: unusually short text extraction")
    return flags


def income_mismatch_flags(app: Application) -> List[str]:
    flags: List[str] = []
    declared = app.income_amount
    for doc in app.documents:
        extracted_income = doc.structured_fields.get("income_amount")
        if declared is not None and extracted_income is not None:
            delta = abs(declared - float(extracted_income))
            if delta >= 20000:
                flags.append(
                    f"{doc.doc_id}: income mismatch (declared {declared:.0f}, extracted {float(extracted_income):.0f})"
                )
    return flags


def manipulated_near_duplicate_flags(app: Application) -> List[str]:
    flags: List[str] = []
    docs = app.documents
    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            a = docs[i]
            b = docs[j]
            if a.doc_type != b.doc_type:
                continue
            sim = text_similarity(a.extracted_text, b.extracted_text)
            if 0.82 <= sim < 0.95:
                a_income = a.structured_fields.get("income_amount")
                b_income = b.structured_fields.get("income_amount")
                if a_income and b_income and abs(float(a_income) - float(b_income)) >= 10000:
                    flags.append(
                        f"{a.doc_id}/{b.doc_id}: near-duplicate text with altered key numeric values"
                    )
    return flags


def certificate_number_duplication_flags(
    app: Application, certificate_registry: dict[str, list[str]]
) -> List[str]:
    flags: List[str] = []
    for doc in app.documents:
        cert = doc.structured_fields.get("certificate_number")
        if not cert:
            continue
        used_by = certificate_registry.get(str(cert).lower(), [])
        external = [x for x in used_by if x != app.application_id]
        if external:
            flags.append(
                f"{doc.doc_id}: certificate number reused across applications ({', '.join(external)})"
            )
    return flags
