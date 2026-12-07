"""转换 Label Studio 原生 JSON 中的人工标注。

预测值和过期的任务元数据不会被视作已审核真值。"""
import argparse
import json
from pathlib import Path
from keyfields_schema import FIELDS, GLOBAL_FIELDS, ITEM_FIELDS

def convert(tasks):
    # 只读取已提交 annotations，不把 predictions 或 meta 快照当人工真值。
    # 一个任务可有多份 annotation，逐份导出；这不等于自动完成质量审核。
    output=[]
    for task in tasks:
        for annotation in task.get('annotations',[]):
            if annotation.get('was_cancelled'):
                continue
            regions={}
            # 按 region ID 汇总 bbox/label/transcription/item_group 控件记录。
            absent=[]
            for r in annotation.get('result',[]):
                if r.get('from_name')=='confirmed_absent':
                    absent=r['value'].get('choices',[])
                elif r.get('id'):
                    regions.setdefault(r['id'],{})[r['from_name']]=r
            data={k:'' for k in GLOBAL_FIELDS}
            items={}
            evidence=[]
            for rid,parts in regions.items():
                labels=parts.get('label',{}).get('value',{}).get('labels',[])
                if not labels:
                    continue
                text='\n'.join(parts.get('transcription',{}).get('value',{}).get('text',[]))
                for label in labels:
                    if label not in FIELDS:
                        raise ValueError('Unknown field: '+label)
                    if label in absent:
                        # 同一字段既有证据又被声明不存在，属于矛盾标注，必须报错。
                        raise ValueError('Field has evidence AND is marked absent: '+label)
                    if label.startswith('line_items.'):
                        group=''.join(parts.get('item_group',{}).get('value',{}).get('text',[])).strip()
                        if not group:
                            raise ValueError('Missing item group for region '+rid)
                        items.setdefault(group,{k:'' for k in ITEM_FIELDS})[label.split('.',1)[1]]=text
                        # 同组同字段重复赋值时后者覆盖前者；审核时需避免重复冲突。
                    else:
                        data[label] = (data[label]+'; '+text).strip('; ') if data[label] else text
                    evidence.append({'field':label,'value':text,'region_id':rid,'rectangle':parts.get('bbox',{}).get('value',{})})
            data['line_items']=list(items.values())
            output.append({'task_id':task['id'],'annotation_id':annotation['id'],'fields':data,
                           'confirmed_absent':absent,'evidence':evidence})
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    result=convert(json.loads(a.input.read_text(encoding='utf-8')))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Exported {len(result)} human annotations (predictions excluded).')
