from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Document:
    doc_id: str
    doc_type: str
    issue_date: Optional[str]
    expiry_date: Optional[str]
    extracted_text: str
    issuing_authority: Optional[str] = None
    language_hint: Optional[str] = None
    structured_fields: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Application:
    application_id: str
    student_id: str
    student_name: str
    scholarship_scheme: str
    income_amount: Optional[float]
    category: Optional[str]
    domicile_state: Optional[str]
    academic_score: Optional[float]
    institution: Optional[str]
    year: Optional[int]
    upload_time: Optional[str] = None
    documents: List[Document] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationResult:
    application_id: str
    student_id: str
    student_name: str
    scholarship_scheme: str
    status: str
    risk_score: int
    risk_level: str
    risk_explanations: List[str]
    eligibility_flags: List[str]
    document_flags: List[str]
    duplicate_flags: List[str]
    fraud_flags: List[str]
    similarity_score: float
    digilocker_status: str
    government_verified: bool
    llm_validation: Dict[str, Any]
    audit_trail: List[Dict[str, Any]]
    extracted_summary: Dict[str, Any]
