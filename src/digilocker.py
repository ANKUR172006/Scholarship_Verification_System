import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .models import Application
from .similarity import text_similarity


@dataclass
class DigiLockerConfig:
    mode: str
    base_url: str
    token_url: str
    documents_url: str
    client_id: str
    client_secret: str
    timeout_seconds: int
    allow_fallback_to_mock: bool


def load_config(mode: str = "auto") -> DigiLockerConfig:
    mode = (mode or os.getenv("DIGILOCKER_MODE", "auto")).strip().lower()
    base_url = os.getenv("DIGILOCKER_BASE_URL", "").rstrip("/")
    token_url = os.getenv("DIGILOCKER_TOKEN_URL", "")
    documents_url = os.getenv("DIGILOCKER_DOCUMENTS_URL", "")
    if base_url and not token_url:
        token_url = f"{base_url}/oauth2/token"
    if base_url and not documents_url:
        documents_url = f"{base_url}/api/v1/documents"
    return DigiLockerConfig(
        mode=mode,
        base_url=base_url,
        token_url=token_url,
        documents_url=documents_url,
        client_id=os.getenv("DIGILOCKER_CLIENT_ID", ""),
        client_secret=os.getenv("DIGILOCKER_CLIENT_SECRET", ""),
        timeout_seconds=int(os.getenv("DIGILOCKER_TIMEOUT_SECONDS", "12")),
        allow_fallback_to_mock=os.getenv("DIGILOCKER_FALLBACK_TO_MOCK", "true").lower()
        in ("1", "true", "yes"),
    )


def _post_form(url: str, data: Dict[str, str], timeout_seconds: int) -> Dict[str, object]:
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
        payload = resp.read().decode("utf-8")
        return json.loads(payload) if payload else {}


def _get_json(url: str, headers: Dict[str, str], timeout_seconds: int) -> Dict[str, object]:
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
        payload = resp.read().decode("utf-8")
        return json.loads(payload) if payload else {}


def _exchange_auth_code(config: DigiLockerConfig, auth_code: str) -> str:
    if not config.token_url:
        raise RuntimeError("DIGILOCKER_TOKEN_URL (or DIGILOCKER_BASE_URL) is required for live mode")
    if not config.client_id or not config.client_secret:
        raise RuntimeError("DIGILOCKER_CLIENT_ID and DIGILOCKER_CLIENT_SECRET are required for live mode")
    token_json = _post_form(
        config.token_url,
        {
            "grant_type": "authorization_code",
            "code": auth_code,
            "client_id": config.client_id,
            "client_secret": config.client_secret,
        },
        config.timeout_seconds,
    )
    access_token = str(token_json.get("access_token", ""))
    if not access_token:
        raise RuntimeError("DigiLocker token response did not include access_token")
    return access_token


def _fetch_live_documents(config: DigiLockerConfig, app: Application) -> List[Dict[str, object]]:
    access_token = str(app.raw.get("digilocker_access_token", "") if isinstance(app.raw, dict) else "")
    auth_code = str(app.raw.get("digilocker_auth_code", "") if isinstance(app.raw, dict) else "")
    if not access_token:
        if not auth_code:
            raise RuntimeError("Provide digilocker_access_token or digilocker_auth_code in application payload")
        access_token = _exchange_auth_code(config, auth_code)
    if not config.documents_url:
        raise RuntimeError("DIGILOCKER_DOCUMENTS_URL (or DIGILOCKER_BASE_URL) is required for live mode")
    docs_json = _get_json(
        config.documents_url,
        headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
        timeout_seconds=config.timeout_seconds,
    )
    docs = docs_json.get("documents", [])
    if not isinstance(docs, list):
        return []
    normalized: List[Dict[str, object]] = []
    for d in docs:
        if not isinstance(d, dict):
            continue
        normalized.append(
            {
                "doc_type": str(d.get("doc_type", d.get("type", ""))).strip().lower(),
                "certificate_number": str(
                    d.get("certificate_number", d.get("cert_no", d.get("reference_number", "")))
                ).strip(),
                "extracted_text": str(d.get("extracted_text", d.get("text", ""))),
            }
        )
    return normalized


def _compare_docs(uploaded_docs, digilocker_docs) -> Tuple[int, float, List[str]]:
    matched = 0
    best = 0.0
    flags: List[str] = []
    for uploaded in uploaded_docs:
        up_cert = (uploaded.structured_fields.get("certificate_number") or "").lower().strip()
        up_type = uploaded.doc_type
        best_doc = 0.0
        matched_by_cert = False
        for dg in digilocker_docs:
            dg_cert = str(dg.get("certificate_number", "")).lower().strip()
            dg_type = str(dg.get("doc_type", "")).lower().strip()
            dg_text = str(dg.get("extracted_text", ""))
            if up_cert and dg_cert and up_cert == dg_cert:
                matched_by_cert = True
                best_doc = 1.0
                break
            if up_type and dg_type and up_type == dg_type:
                best_doc = max(best_doc, text_similarity(uploaded.extracted_text, dg_text))
        if matched_by_cert or best_doc >= 0.88:
            matched += 1
            best = max(best, best_doc)
        else:
            flags.append(f"{uploaded.doc_id}: no strong DigiLocker match")
    ratio = matched / max(len(uploaded_docs), 1)
    return matched, max(best, ratio), flags


def verify_with_digilocker(app: Application, mode: str = "auto") -> Dict[str, object]:
    config = load_config(mode=mode)
    mock_docs = app.raw.get("digilocker_docs", []) if isinstance(app.raw, dict) else []

    use_live = config.mode == "live" or (
        config.mode == "auto" and bool(config.base_url or config.documents_url or config.token_url)
    )

    if use_live:
        try:
            docs = _fetch_live_documents(config, app)
            if not docs:
                return {
                    "status": "Not Linked",
                    "government_verified": False,
                    "matched_docs": 0,
                    "match_score": 0.0,
                    "verification_source": "uploaded_only",
                    "flags": ["No DigiLocker documents returned from API"],
                }
            matched, score, flags = _compare_docs(app.documents, docs)
            verified = (matched / max(len(app.documents), 1)) >= 0.6
            return {
                "status": "Government Verified" if verified else "Partially Verified",
                "government_verified": verified,
                "matched_docs": matched,
                "match_score": round(score, 2),
                "verification_source": "digilocker_live_api",
                "flags": flags,
            }
        except (RuntimeError, urllib.error.URLError, TimeoutError, ValueError) as exc:
            if not config.allow_fallback_to_mock:
                return {
                    "status": "Live Integration Error",
                    "government_verified": False,
                    "matched_docs": 0,
                    "match_score": 0.0,
                    "verification_source": "uploaded_only",
                    "flags": [f"DigiLocker live mode failed: {exc}"],
                }
            # fallback to mock below
            mock_docs = mock_docs or []

    if not mock_docs:
        return {
            "status": "Not Linked",
            "government_verified": False,
            "matched_docs": 0,
            "match_score": 0.0,
            "verification_source": "uploaded_only",
            "flags": ["No DigiLocker documents linked"],
        }

    matched, score, flags = _compare_docs(app.documents, mock_docs)
    verified = (matched / max(len(app.documents), 1)) >= 0.6
    return {
        "status": "Government Verified" if verified else "Partially Verified",
        "government_verified": verified,
        "matched_docs": matched,
        "match_score": round(score, 2),
        "verification_source": "digilocker_mock",
        "flags": flags,
    }
