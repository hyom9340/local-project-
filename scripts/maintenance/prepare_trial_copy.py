import hashlib, json, shutil
from pathlib import Path
WORKSPACE_ROOT=Path(__file__).resolve().parents[3]
src=WORKSPACE_ROOT/'keyfields-update'; dst=WORKSPACE_ROOT/'keyfields-azure-rules-trial'
if dst.exists() and any(dst.iterdir()): raise SystemExit('Trial destination exists; refusing overwrite')
dst.mkdir(exist_ok=True)
hashes={}
for p in src.rglob('*'):
    rel=p.relative_to(src)
    if any(x.startswith('.') or x in {'models','archive','data','__pycache__','pipeline-output'} for x in rel.parts): continue
    if any(q.is_symlink() or getattr(q.lstat(), 'st_reparse_tag', 0)==0xA0000003 for q in [p,*p.parents] if q!=src.parent): continue
    if not p.is_file(): continue
    if rel.parts[0]=='demo' and 'selected-input' not in rel.parts: continue
    target=dst/rel; target.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,target)
    hashes[str(rel)]=hashlib.sha256(p.read_bytes()).hexdigest()
(dst/'original_hashes.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
print('Copied',len(hashes),'files; no environments, model caches or databases copied')
