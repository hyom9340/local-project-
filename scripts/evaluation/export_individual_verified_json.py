import json
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST = PROJECT_ROOT / "runs" / "evaluation_30" / "manifest.json"


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    source_dir = Path(manifest["selected"][0]["azure_json"]).parent
    output_dir = source_dir / "evaluation_30_compare"
    output_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for sample in manifest["selected"]:
        test_source = Path(sample["azure_json"])
        test_target = output_dir / f'{sample["document"]}.json'
        target = output_dir / f'{sample["document"]}.verified.json'
        shutil.copy2(test_source, test_target)
        payload = {
            "document": sample["document"],
            "source": "Model visual review performed in the prior Codex conversation",
            "independent_human_review": False,
            "original": sample.get("original"),
            "test_json": sample.get("azure_json"),
            "verified_fields": sample["field_reviews"],
        }
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        written.append({"test": str(test_target), "verified": str(target)})
    print(json.dumps({"samples": len(written), "json_files": len(written) * 2, "output_dir": str(output_dir), "pairs": written}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
