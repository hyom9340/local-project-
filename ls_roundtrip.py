"""Real Label Studio API roundtrip in an isolated SQLite database; synthetic edits."""
import os, sys, json, copy
from pathlib import Path
ROOT=Path(__file__).resolve().parent
RUN=ROOT/'runs/initial'
STATE=ROOT/'ls-trial-data'; STATE.mkdir(exist_ok=True)
os.environ.update(DJANGO_SETTINGS_MODULE='label_studio.core.settings.label_studio',
 LABEL_STUDIO_BASE_DATA_DIR=str(STATE),DATABASE_NAME=str(STATE/'label_studio.sqlite3'),
 COLLECT_ANALYTICS='False',LATEST_VERSION_CHECK='False',SENTRY_DSN='',FRONTEND_SENTRY_DSN='')
import label_studio
sys.path.insert(0,str(Path(label_studio.__file__).parent))
import django
django.setup()
from django.core.management import call_command
from django.conf import settings
assert Path(settings.DATABASES['default']['NAME']).resolve()==(STATE/'label_studio.sqlite3').resolve()
call_command('migrate',verbosity=0,interactive=False)
from users.models import User
from organizations.models import Organization
from rest_framework.test import APIClient
user,_=User.objects.get_or_create(email='trial@example.local',defaults={'username':'trial'})
org,_=Organization.objects.get_or_create(title='Isolated OCR Trial',defaults={'created_by':user})
org.add_user(user)
user.active_organization=org; user.save()
client=APIClient(); client.force_authenticate(user=user)
def request(method,url,payload=None):
    r=getattr(client,method)(url,payload,format='json') if payload is not None else getattr(client,method)(url)
    if r.status_code>=300: raise RuntimeError(f'{url}: {r.status_code}: {r.content[:1500]}')
    return r
report={'synthetic_edits':True,'ground_truth':False,'projects':[]}
for engine in ['azure','local']:
    tasks=json.loads((RUN/f'{engine}_tasks.json').read_text(encoding='utf-8'))
    review=json.loads((ROOT/'sample_review.json').read_text(encoding='utf-8'))
    tasks=[t for t in tasks if t['meta']['document_id'] in review['accepted']]
    for t in tasks: t['meta']['synthetic_test_project']=True
    # Separate operation test project; no synthetic annotation enters evaluation data.
    project=request('post','/api/projects/',{'title':f'{engine} roundtrip OPERATION TEST',
              'label_config':(RUN/'label_config.xml').read_text(encoding='utf-8')}).json()
    pid=project['id']
    imported=request('post',f'/api/projects/{pid}/import?return_task_ids=true',tasks).json()
    from tasks.models import Task
    task=Task.objects.filter(project_id=pid).order_by('id').first()
    result=copy.deepcopy(tasks[0]['predictions'][0]['result'])
    typed=next(r for r in result if r['from_name']=='typed_fields')
    vals=json.loads(typed['value']['text'][0]); vals['paid']=False; vals['gst']=0; vals['payment_due_date']=None
    typed['value']['text']=[json.dumps(vals)]
    # Simulate a text edit and a polygon edit, and add a missing field with no polygon.
    for r in result:
        if r['from_name']=='transcription': r['value']['text']=['SYNTHETIC EDIT']; break
    for r in result:
        if r['from_name']=='field':
            r['value']['points'][0][0]+=0.01; break
    result.append({'from_name':'confirmed_absent','to_name':'image','type':'choices','value':{'choices':['payment_due_date']}})
    created=request('post',f'/api/tasks/{task.id}/annotations/',{'result':result}).json()
    exported=request('get',f'/api/projects/{pid}/export?exportType=JSON')
    data=json.loads(b''.join(exported.streaming_content) if getattr(exported,'streaming',False) else exported.content)
    match=next(t for t in data if t['id']==task.id)
    annotation=next(a for a in match['annotations'] if a['id']==created['id'])
    assert annotation['result']==result
    (RUN/f'{engine}_actual_ls_export.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    report['projects'].append({'engine':engine,'project_id':pid,'import':imported,'annotation_id':created['id'],'roundtrip_exact':True})
(RUN/'ls_roundtrip_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
