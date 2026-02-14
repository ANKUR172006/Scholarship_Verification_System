import csv
import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional


def parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    parts = value.split("-")
    if len(parts) != 3:
        return None
    try:
        y, m, d = [int(x) for x in parts]
        return date(y, m, d)
    except ValueError:
        return None


def load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def dump_json(path: str, payload: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=True)


def dump_csv(path: str, rows: List[Dict[str, Any]]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        with open(target, "w", encoding="utf-8", newline="") as f:
            f.write("")
        return
    headers = list(rows[0].keys())
    with open(target, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
