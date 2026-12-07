"""Read submitted annotations; reject unreviewed metadata and conflicting states."""
import argparse,json
from pathlib import Path
from trial import FIELDS,ITEMS,LABELS

def validate(fields):
    def check(v,t):
        if v is None: return
        if t=='number' and (isinstance(v,bool) or not isinstance(v,(int,float))): raise ValueError('Expected number')
        if t=='boolean' and not isinstance(v,bool): raise ValueError('Expected boolean')
        if t in ('date','string') and not isinstance(v,str): raise ValueError('Expected string/date')
        if t=='array' and not isinstance(v,list): raise ValueError('Expected array')
    for k,v in fields.items():
        if k not in FIELDS: raise ValueError('Unknown field '+k)
        check(v,FIELDS[k])
        if k=='line_items' and v is not None:
            for item in v:
                for key,val in item.items():
                    if key not in ITEMS: raise ValueError('Unknown item field')
                    check(val,ITEMS[key])

def convert(tasks):
    out=[]
    for task in tasks:
        for ann in task.get('annotations',[]):
            if ann.get('was_cancelled'): continue
            fields={}; absent=[]; regions={}
            for r in ann.get('result',[]):
                name=r['from_name']
                if name=='typed_fields': fields=json.loads(r['value']['text'][0])
                elif name=='confirmed_absent': absent=r['value']['choices']
                elif r.get('id'): regions.setdefault(r['id'],{})[name]=r
            validate(fields)
            if any(k not in LABELS for k in absent): raise ValueError('Unknown absent field')
            for k in absent:
                if k in fields and fields[k] is not None: raise ValueError('Non-null field marked absent')
            for region in regions.values():
                for k in region.get('field',{}).get('value',{}).get('polygonlabels',[]):
                    if k in absent: raise ValueError('Present region marked absent')
            out.append({'task_id':task['id'],'annotation_id':ann['id'],'document_id':task.get('meta',{}).get('document_id'),
                'page':task.get('meta',{}).get('page'),'fields':fields,'confirmed_absent':absent,
                'regions':regions,'review_status':'submitted_requires_quality_review','ground_truth':False})
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.write_text(json.dumps(convert(json.loads(a.input.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2),encoding='utf-8')
