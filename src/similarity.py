from difflib import SequenceMatcher
from typing import Dict, List, Tuple

from .models import Application


def text_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.strip().lower(), b.strip().lower()).ratio()


def token_jaccard(a: str, b: str) -> float:
    ta = {x for x in a.lower().split() if len(x) > 2}
    tb = {x for x in b.lower().split() if len(x) > 2}
    if not ta and not tb:
        return 1.0
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def detect_duplicate_documents(
    applications: List[Application],
    existing_records: List[Application] | None = None,
    threshold: float = 0.9,
) -> Dict[str, Dict[str, object]]:
    duplicate_signals: Dict[str, Dict[str, object]] = {
        app.application_id: {"flags": [], "max_similarity": 0.0} for app in applications
    }
    seen: List[Tuple[str, str, str]] = []
    for old in existing_records or []:
        for d in old.documents:
            seen.append((old.application_id, d.doc_id, d.extracted_text))

    for app in applications:
        for doc in app.documents:
            for prev_app_id, prev_doc_id, prev_text in seen:
                seq = text_similarity(doc.extracted_text, prev_text)
                jac = token_jaccard(doc.extracted_text, prev_text)
                duplicate_signals[app.application_id]["max_similarity"] = max(
                    float(duplicate_signals[app.application_id]["max_similarity"]), seq, jac
                )
                if seq >= threshold or jac >= threshold:
                    duplicate_signals[app.application_id]["flags"].append(
                        f"Possible duplicate/reused doc {doc.doc_id} similar to {prev_doc_id} from {prev_app_id} (seq={seq:.2f}, token={jac:.2f})"
                    )
            seen.append((app.application_id, doc.doc_id, doc.extracted_text))
    return duplicate_signals
