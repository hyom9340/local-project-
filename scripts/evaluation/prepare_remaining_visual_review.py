import json
from pathlib import Path

DATASET = Path(r"C:\Users\James\Downloads\dataset\dataset")
AZURE = Path(r"C:\Users\James\Downloads\OneDrive_1_2026-9-10")
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DONE = PROJECT_ROOT / "runs" / "evaluation_30" / "manifest.json"
OUT = PROJECT_ROOT / "runs" / "remaining_visual_review" / "manifest.json"


def azure_value(node):
    typ = node.get("type")
    if typ == "array":
        return [azure_value(x) for x in node.get("valueArray", [])]
    if typ == "object":
        return {k: azure_value(v) for k, v in node.get("valueObject", {}).items()}
    return node.get({"string": "valueString", "number": "valueNumber", "date": "valueDate", "boolean": "valueBoolean"}.get(typ, ""))


def main():
    completed = {s["document"] for s in json.loads(DONE.read_text(encoding="utf-8"))["selected"]}
    originals = {}
    for path in DATASET.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".pdf"}:
            originals.setdefault(path.stem, []).append(path)
    records = []
    for azure_path in sorted(AZURE.glob("*.json"), key=lambda p: p.stem):
        if azure_path.stem in completed or len(originals.get(azure_path.stem, [])) != 1:
            continue
        doc = json.loads(azure_path.read_text(encoding="utf-8"))
        content = doc.get("contents", [{}])[0]
        records.append({
            "document": azure_path.stem,
            "original": str(originals[azure_path.stem][0]),
            "azure_json": str(azure_path),
            "pages": len(content.get("pages", [])),
            "azure_candidates": {k: azure_value(v) for k, v in content.get("fields", {}).items()},
            "visual_review": "pending",
            "verified_fields": {},
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"source": "model_visual_review", "records": records}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"remaining_matched": len(records), "output": str(OUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
