from datetime import datetime, timezone
from typing import Any, Dict, List


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def build_audit_trail(
    application_id: str,
    verification_source: str,
    risk_score: int,
    status: str,
    upload_time: str | None = None,
    admin_action: str | None = None,
) -> List[Dict[str, Any]]:
    now = utc_now_iso()
    trail: List[Dict[str, Any]] = []
    trail.append(
        {
            "timestamp": upload_time or now,
            "event": "UPLOAD_RECEIVED",
            "application_id": application_id,
            "source": "student_portal",
        }
    )
    trail.append(
        {
            "timestamp": now,
            "event": "RISK_CALCULATED",
            "application_id": application_id,
            "risk_score": risk_score,
            "verification_source": verification_source,
        }
    )
    trail.append(
        {
            "timestamp": now,
            "event": "DECISION_COMPUTED",
            "application_id": application_id,
            "decision": status,
        }
    )
    trail.append(
        {
            "timestamp": now,
            "event": "ADMIN_ACTION",
            "application_id": application_id,
            "action": admin_action or "PENDING_REVIEW",
        }
    )
    return trail
