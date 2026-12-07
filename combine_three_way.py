"""Create a traceable three-way comparison artifact.

This deliberately does not silently choose a winner. Azure, local rules, and
Paddle native evidence remain separate; a consensus value is emitted only
when the available typed values agree exactly.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Any

def _read(path: Path | None) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path else None

def _typed(value: Any) -> Any:
    if isinstance(value, dict) and "value" in value: return value["value"]
    return value

def _azure_fields(doc: dict[str, Any] | None) -> dict[str, Any]:
    if not doc: return {}
    if "contents" not in doc: return doc.get("fields", {})
    from trial import value
    contents = doc.get("contents") or []
    return {name: value(node) for name, node in (contents[0].get("fields", {}) if contents else {}).items()}

def combine(azure: dict[str, Any] | None, local: dict[str, Any] | None,
            native: dict[str, Any] | None) -> dict[str, Any]:
    azure_values = _azure_fields(azure)
    local_values = (local or {}).get("fields", {})
    fields = set(azure_values) | set(local_values)
    merged = {}
    for name in sorted(fields):
        vals = {}
        for source, source_fields in (("azure", azure_values), ("local_rules", local_values)):
            if name in source_fields: vals[source] = _typed(source_fields[name])
        non_null = [v for v in vals.values() if v is not None]
        consensus = non_null[0] if non_null and all(v == non_null[0] for v in non_null[1:]) else None
        merged[name] = {"values": vals, "consensus": consensus,
                        "status": "agreed" if consensus is not None else "needs_review"}
    return {"source_engine": "three_way_comparison", "ground_truth": False,
            "fields": merged,
            "azure": azure or {}, "local_rules": local or {},
            "paddle_native": native or {},
            "review_required": True,
            "notes": ["Consensus is agreement between predictions, not ground truth.",
                      "Native Paddle blocks are retained for row/order evidence."]}

def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--azure", type=Path)
    p.add_argument("--local", type=Path)
    p.add_argument("--native", type=Path)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    result = combine(_read(a.azure), _read(a.local), _read(a.native))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(a.output)

if __name__ == "__main__": main()
