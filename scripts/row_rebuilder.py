"""Geometry-first row reconstruction for OCR lines."""
from __future__ import annotations
from statistics import median
from typing import Any

def _box(line: dict[str, Any]) -> tuple[float, float, float, float]:
    box = line.get("box") or line.get("bbox")
    if not box:
        return (0, 0, 0, 0)
    if isinstance(box[0], (list, tuple)):
        xs = [float(p[0]) for p in box]; ys = [float(p[1]) for p in box]
        return min(xs), min(ys), max(xs), max(ys)
    return tuple(map(float, box[:4]))

def rebuild_rows(lines: list[dict[str, Any]], tolerance_factor: float = 0.55) -> list[dict[str, Any]]:
    """Cluster OCR lines by vertical center and preserve left-to-right order.

    Each returned row has a stable row_id, source line_ids and a union bbox.
    It does not decide whether a row is an item; that remains a field rule.
    """
    usable = []
    heights = []
    for index, line in enumerate(lines):
        x1, y1, x2, y2 = _box(line)
        if x2 <= x1 or y2 <= y1:
            continue
        line_id = line.get("line_id") or f"line-{index + 1:04d}"
        usable.append({**line, "line_id": line_id, "_box": (x1, y1, x2, y2), "_cy": (y1 + y2) / 2})
        heights.append(y2 - y1)
    tolerance = max(2.0, (median(heights) if heights else 10.0) * tolerance_factor)
    rows: list[dict[str, Any]] = []
    for line in sorted(usable, key=lambda x: (x["_cy"], x["_box"][0])):
        row = next((r for r in rows if abs(r["cy"] - line["_cy"]) <= tolerance), None)
        if row is None:
            row = {"row_id": len(rows) + 1, "cy": line["_cy"], "lines": []}
            rows.append(row)
        row["lines"].append(line)
        row["cy"] = sum(x["_cy"] for x in row["lines"]) / len(row["lines"])
    result = []
    for row in sorted(rows, key=lambda x: x["cy"]):
        ordered = sorted(row["lines"], key=lambda x: x["_box"][0])
        x1 = min(x["_box"][0] for x in ordered); y1 = min(x["_box"][1] for x in ordered)
        x2 = max(x["_box"][2] for x in ordered); y2 = max(x["_box"][3] for x in ordered)
        result.append({"row_id": row["row_id"], "text": " ".join(x.get("text", "").strip() for x in ordered).strip(),
                       "line_ids": [x["line_id"] for x in ordered], "bbox": [x1, y1, x2, y2],
                       "lines": [{k: v for k, v in x.items() if not k.startswith("_")} for x in ordered]})
    return result

