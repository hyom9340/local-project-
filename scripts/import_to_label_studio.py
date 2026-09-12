"""Create a compatible Label Studio project and import OCR annotations."""
from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from pathlib import Path


def request(url: str, token: str, method: str, payload: object) -> object:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={"Authorization": f"Token {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Label Studio API returned HTTP {error.code}: {detail}") from error
    except urllib.error.URLError as error:
        raise SystemExit(f"Cannot connect to Label Studio: {error.reason}") from error


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path, help="Generated labelstudio_import.json")
    parser.add_argument("--url", default="http://localhost:8080")
    parser.add_argument("--token", default=os.environ.get("LABEL_STUDIO_API_KEY"))
    parser.add_argument("--title", default="Tax Invoice OCR Review")
    parser.add_argument("--config", type=Path, default=root / "label-studio/keyfields_label_config.xml")
    args = parser.parse_args()

    if not args.token:
        parser.error("Provide --token or set LABEL_STUDIO_API_KEY")
    if not args.tasks.is_file():
        parser.error(f"Tasks file not found: {args.tasks}")
    if not args.config.is_file():
        parser.error(f"Label config not found: {args.config}")
    tasks = json.loads(args.tasks.read_text(encoding="utf-8"))
    if not isinstance(tasks, list) or not tasks:
        parser.error("Tasks JSON must be a non-empty list")

    base = args.url.rstrip("/")
    project = request(
        f"{base}/api/projects",
        args.token,
        "POST",
        {"title": args.title, "label_config": args.config.read_text(encoding="utf-8")},
    )
    project_id = project.get("id") if isinstance(project, dict) else None
    if not project_id:
        raise SystemExit(f"Project creation returned no id: {project}")
    imported = request(f"{base}/api/projects/{project_id}/import", args.token, "POST", tasks)
    print(json.dumps({"project_id": project_id, "project_url": f"{base}/projects/{project_id}", "import": imported}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
