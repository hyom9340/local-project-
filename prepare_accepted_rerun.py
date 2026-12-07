"""Prepare a clean run directory containing only identity-reviewed samples."""
from __future__ import annotations
import argparse, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=ROOT / "runs/initial")
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    if a.output.exists(): raise ValueError("Use a new output directory")
    accepted = set(json.loads((ROOT / "sample_review.json").read_text(encoding="utf-8"))["accepted"])
    tasks = json.loads((a.source / "azure_tasks.json").read_text(encoding="utf-8"))
    tasks = [t for t in tasks if t["meta"]["document_id"] in accepted]
    a.output.mkdir(parents=True)
    (a.output / "azure_tasks.json").write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copy2(a.source / "label_config.xml", a.output / "label_config.xml")
    (a.output / "images").mkdir()
    for task in tasks:
        doc, page = task["meta"]["document_id"], task["meta"]["page"]
        shutil.copy2(a.source / "images" / f"{doc}-p{page}.png", a.output / "images" / f"{doc}-p{page}.png")
    print(f"prepared={len(tasks)}")

if __name__ == "__main__": main()
