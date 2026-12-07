"""Initialize a password only for the newly created isolated trial user."""
import os,sys,secrets,json
from pathlib import Path
root=Path(__file__).resolve().parent; state=root/'ls-trial-data'
os.environ.update(DJANGO_SETTINGS_MODULE='label_studio.core.settings.label_studio',LABEL_STUDIO_BASE_DATA_DIR=str(state),DATABASE_NAME=str(state/'label_studio.sqlite3'),COLLECT_ANALYTICS='False')
import label_studio
sys.path.insert(0,str(Path(label_studio.__file__).parent))
import django
django.setup()
from django.conf import settings
assert Path(settings.DATABASES['default']['NAME']).resolve()==state/'label_studio.sqlite3'
from users.models import User
u=User.objects.get(email='trial@example.local')
p=root/'ls-trial-data/login.json'
if not p.exists():
    password=secrets.token_urlsafe(20);u.set_password(password);u.save()
    p.write_text(json.dumps({'email':u.email,'password':password}),encoding='utf-8')
print(p.read_text(encoding='utf-8'))
