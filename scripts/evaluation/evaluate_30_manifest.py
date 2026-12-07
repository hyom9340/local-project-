import json
from pathlib import Path

ORIGINALS = Path(r"C:\Users\James\Downloads\dataset")
AZURE = Path(r"C:\Users\James\Downloads\OneDrive_1_2026-9-10")
PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT = PROJECT_ROOT / "runs" / "evaluation_30"

def category(p):
    return p.stem.split("-", 1)[0]

def azure_value(node):
    typ = node.get("type")
    if typ == "array":
        return [azure_value(x) for x in node.get("valueArray", [])]
    if typ == "object":
        return {k: azure_value(v) for k, v in node.get("valueObject", {}).items()}
    return node.get({"string": "valueString", "number": "valueNumber",
                     "date": "valueDate", "boolean": "valueBoolean"}.get(typ, ""))

def main():
    images = {}
    for p in ORIGINALS.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".pdf"}:
            images.setdefault(p.stem, []).append(p)
    selected = []
    limits = {"b": 1, "cc": 10, "r": 6, "ti": 13}
    counts = {k: 0 for k in limits}
    for jp in sorted(AZURE.rglob("*.json"), key=lambda p: p.stem):
        cat = category(jp)
        if cat not in limits or counts[cat] >= limits[cat]:
            continue
        matches = images.get(jp.stem, [])
        if len(matches) != 1:
            continue
        doc = json.loads(jp.read_text(encoding="utf-8"))
        content = doc.get("contents", [{}])[0]
        pages = content.get("pages", [])
        selected.append({
            "document": jp.stem,
            "category": cat,
            "original": str(matches[0]),
            "azure_json": str(jp),
            "pages": len(pages),
            "azure_candidates": {k: azure_value(v) for k, v in content.get("fields", {}).items()},
            "manual_review": "pending",
            "field_reviews": {},
        })
        counts[cat] += 1
    if len(selected) != 30:
        raise SystemExit(f"Expected 30 matched samples, found {len(selected)}: {counts}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "manifest.json").write_text(
        json.dumps({"purpose": "30-sample manual ground-truth review", "counts": counts,
                    "selected": selected}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"count": len(selected), "counts": counts, "output": str(OUT / 'manifest.json')}))

if __name__ == "__main__":
    main()
