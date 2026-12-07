"""Split new Key Fields results into the existing EFTPOS filename categories.

Input is one structured_outputs.json file or a directory containing JSON files.
The output keeps one record per source file and writes category-specific indexes.
No values are treated as ground truth; field_status is preserved as-is.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from keyfields_schema import VERSION

PREFIX_RE = re.compile(r"^(b|cc|r|ti)-", re.IGNORECASE)


def category_for(name: str) -> str:
    match = PREFIX_RE.match(Path(name).name)
    return match.group(1).lower() if match else "unsorted"


def read_records(path: Path) -> list[dict[str, Any]]:
    paths = [path] if path.is_file() else sorted(path.glob("*.json"))
    records: list[dict[str, Any]] = []
    for item in paths:
        value = json.loads(item.read_text(encoding="utf-8"))
        if isinstance(value, list):
            records.extend(x for x in value if isinstance(x, dict))
        elif isinstance(value, dict):
            records.append(value)
        else:
            raise ValueError(f"Unsupported JSON root in {item}: {type(value).__name__}")
    return records


def split_record(record: dict[str, Any]) -> dict[str, Any]:
    source_name = str(record.get("source_name") or record.get("filename") or "")
    structured = record.get("structured_output") or record.get("fields") or {}
    status = record.get("field_status") or {}
    return {
        "source_name": source_name,
        "category": category_for(source_name),
        "source_path": record.get("source_path"),
        "sha256": record.get("sha256"),
        "width": record.get("width"),
        "height": record.get("height"),
        "structured_output": structured,
        "field_status": status,
        "ground_truth": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, help="structured_outputs.json or a directory")
    parser.add_argument("output", type=Path, help="category output directory")
    args = parser.parse_args()

    records = [split_record(x) for x in read_records(args.input)]
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        groups[record["category"]].append(record)

    args.output.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {
        "schema": VERSION,
        "ground_truth": False,
        "total": len(records),
        "categories": {},
    }
    for category in sorted(groups):
        items = sorted(groups[category], key=lambda x: x["source_name"])
        category_dir = args.output / category
        category_dir.mkdir(exist_ok=True)
        (category_dir / "records.json").write_text(
            json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        for item in items:
            stem = Path(item["source_name"]).stem or f"record-{len(items)}"
            (category_dir / f"{stem}.json").write_text(
                json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        statuses = Counter(
            status
            for item in items
            for status in (item["field_status"] or {}).values()
        )
        summary["categories"][category] = {
            "count": len(items),
            "files": [item["source_name"] for item in items],
            "field_status_counts": dict(statuses),
        }
    (args.output / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({"total": len(records), "categories": {k: len(v) for k, v in groups.items()}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
