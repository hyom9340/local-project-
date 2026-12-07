"""Turn CORD menu annotations into stable row records.

Development adapter only; CORD is not ground truth for the Australian files.
"""
from __future__ import annotations
from typing import Any

def cord_rows(annotation: dict[str, Any]) -> list[dict[str, Any]]:
    parsed = annotation.get("gt_parse", annotation)
    menu = parsed.get("menu", []) if isinstance(parsed, dict) else []
    if isinstance(menu, dict):
        menu = [menu]
    rows = []
    for index, item in enumerate(menu or [], 1):
        if not isinstance(item, dict):
            item = {"value": item}
        rows.append({"row_id": index, "source": "cord.menu", "fields": dict(item),
                     "text": " | ".join(str(v) for v in item.values() if v not in (None, ""))})
    return rows
