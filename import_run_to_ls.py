"""Import one prediction JSON into the isolated trial Label Studio database."""
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "ls-trial-data"
os.environ.update(DJANGO_SETTINGS_MODULE="label_studio.core.settings.label_studio",
    LABEL_STUDIO_BASE_DATA_DIR=str(STATE), DATABASE_NAME=str(STATE / "label_studio.sqlite3"),
    COLLECT_ANALYTICS="False", LATEST_VERSION_CHECK="False", SENTRY_DSN="", FRONTEND_SENTRY_DSN="")
import label_studio
if getattr(label_studio, "__file__", None):
    sys.path.insert(0, str(Path(label_studio.__file__).parent))
elif getattr(label_studio, "__path__", None):
    sys.path.insert(0, str(Path(next(iter(label_studio.__path__))).parent))
import django
django.setup()
from rest_framework.test import APIClient
from users.models import User

def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("tasks", type=Path)
    p.add_argument("config", type=Path)
    p.add_argument("--title", required=True)
    a = p.parse_args()
    user = User.objects.get(email="trial@example.local")
    client = APIClient(); client.force_authenticate(user=user)
    response = client.post("/api/projects/", {"title": a.title,
        "label_config": a.config.read_text(encoding="utf-8")}, format="json")
    if response.status_code >= 300: raise RuntimeError(response.content[:1500])
    project = response.json()
    tasks = json.loads(a.tasks.read_text(encoding="utf-8"))
    imported = client.post(f"/api/projects/{project['id']}/import?return_task_ids=true", tasks, format="json")
    if imported.status_code >= 300: raise RuntimeError(imported.content[:1500])
    print(json.dumps({"project_id": project["id"], "title": a.title, "import": imported.json()}))

if __name__ == "__main__": main()
