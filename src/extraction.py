import re
from typing import Dict, Optional

from .models import Document

DOC_TYPE_ALIASES = {
    "income_certificate": [
        "income certificate",
        "income cert",
        "annual income",
        "aay praman patra",
        "आय प्रमाण पत्र",
    ],
    "category_certificate": [
        "caste certificate",
        "category certificate",
        "जाति प्रमाण पत्र",
        "वर्ग प्रमाण पत्र",
    ],
    "domicile_certificate": [
        "domicile certificate",
        "residence certificate",
        "अधिवास प्रमाण पत्र",
        "निवास प्रमाण पत्र",
    ],
    "marksheet": ["marksheet", "mark sheet", "grade card", "अंकतालिका", "मार्कशीट"],
}

CATEGORY_MAP = {
    "sc": "SC",
    "st": "ST",
    "obc": "OBC",
    "ews": "EWS",
    "general": "General",
    "अनुसूचित जाति": "SC",
    "अनुसूचित जनजाति": "ST",
    "अन्य पिछड़ा वर्ग": "OBC",
    "सामान्य": "General",
}


def detect_language(text: str) -> str:
    has_devanagari = bool(re.search(r"[\u0900-\u097F]", text))
    has_latin = bool(re.search(r"[A-Za-z]", text))
    if has_devanagari and has_latin:
        return "mixed_en_hi"
    if has_devanagari:
        return "hindi"
    return "english"


def normalize_doc_type(raw_doc_type: str, text: str) -> str:
    candidate = f"{raw_doc_type} {text}".lower()
    for canonical, aliases in DOC_TYPE_ALIASES.items():
        if any(alias in candidate for alias in aliases):
            return canonical
    return raw_doc_type.strip().lower() if raw_doc_type else "unknown"


def extract_income_amount(text: str) -> Optional[float]:
    patterns = [
        r"(?:inr|rs\.?|rupees)\s*[:\-]?\s*([0-9][0-9,]{3,})",
        r"(?:annual income|family income)\s*[:\-]?\s*([0-9][0-9,]{3,})",
        r"(?:वार्षिक आय|कुल आय)\s*[:\-]?\s*([0-9][0-9,]{3,})",
    ]
    lowered = text.lower()
    for pat in patterns:
        m = re.search(pat, lowered, flags=re.IGNORECASE)
        if m:
            raw = m.group(1).replace(",", "")
            try:
                return float(raw)
            except ValueError:
                return None
    return None


def extract_issuing_authority(text: str) -> Optional[str]:
    patterns = [
        r"(?:issued by|issuing authority)\s*[:\-]?\s*([A-Za-z .,&-]{4,80})",
        r"(?:जारीकर्ता|द्वारा जारी)\s*[:\-]?\s*([\u0900-\u097FA-Za-z .,&-]{4,80})",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip(" .,-")
    return None


def extract_validity_date(text: str) -> Optional[str]:
    iso = re.search(r"(20[0-9]{2}-[0-1][0-9]-[0-3][0-9])", text)
    if iso:
        return iso.group(1)
    dmy = re.search(r"([0-3][0-9])[/-]([0-1][0-9])[/-](20[0-9]{2})", text)
    if dmy:
        day, month, year = dmy.groups()
        return f"{year}-{month}-{day}"
    return None


def extract_category(text: str) -> Optional[str]:
    lowered = text.lower()
    for k, v in CATEGORY_MAP.items():
        if k in lowered:
            return v
    return None


def extract_institution(text: str) -> Optional[str]:
    patterns = [
        r"(?:institution|college|विद्यालय|महाविद्यालय)\s*[:\-]?\s*([A-Za-z\u0900-\u097F .,&-]{4,80})",
        r"(?:studying at|enrolled at)\s*([A-Za-z\u0900-\u097F .,&-]{4,80})",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip(" .,-")
    return None


def extract_academic_year(text: str) -> Optional[int]:
    m = re.search(r"(20[0-9]{2})\s*[-/]\s*(?:20)?([0-9]{2})", text)
    if m:
        return int(m.group(1))
    single = re.search(r"(academic year|शैक्षणिक वर्ष)\s*[:\-]?\s*(20[0-9]{2})", text, re.IGNORECASE)
    if single:
        return int(single.group(2))
    return None


def extract_certificate_number(text: str) -> Optional[str]:
    patterns = [
        r"(?:certificate no|cert no|certificate number|ref no)\s*[:#-]?\s*([A-Za-z0-9/-]{5,30})",
        r"(?:प्रमाण पत्र संख्या|प्रमाणपत्र क्रमांक)\s*[:#-]?\s*([A-Za-z0-9/-]{5,30})",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


def extract_structured_fields(doc: Document) -> Dict[str, object]:
    text = doc.extracted_text or ""
    return {
        "doc_type": normalize_doc_type(doc.doc_type, text),
        "language_hint": detect_language(text),
        "income_amount": extract_income_amount(text),
        "issuing_authority": extract_issuing_authority(text),
        "validity_date": extract_validity_date(text),
        "category": extract_category(text),
        "institution": extract_institution(text),
        "academic_year": extract_academic_year(text),
        "certificate_number": extract_certificate_number(text),
    }
