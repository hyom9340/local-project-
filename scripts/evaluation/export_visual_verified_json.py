import json
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST = PROJECT_ROOT / "runs" / "evaluation_30" / "manifest.json"
OUTPUT = MANIFEST.with_name("visual_verified_ground_truth.json")


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    records = []
    for sample in manifest["selected"]:
        records.append({
            "document": sample["document"],
            "category": sample.get("category"),
            "original": sample.get("original"),
            "pages": sample.get("pages"),
            "review_status": sample.get("manual_review"),
            "verified_fields": sample.get("field_reviews", {}),
        })

    output = {
        "schema_version": "1.0",
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "record_count": len(records),
        "provenance": {
            "source": "Model visual review performed in the prior Codex conversation",
            "source_manifest": str(MANIFEST),
            "independent_human_review": False,
            "warning": "This is a model-produced reference set, not independently human-verified ground truth. Some line_items were copied from azure_candidates or set to an empty list by the preparation script.",
        },
        "records": records,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
