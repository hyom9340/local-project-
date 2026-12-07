"""校验图像字节、方向、尺寸、控件、字段标签与区域标识。"""
import argparse
import base64
import hashlib
import io
import json
import math
import xml.etree.ElementTree as ET
from PIL import Image

def validate(tasks,xml):
    # 读取目标模板，再检查内嵌图像哈希、方向、尺寸及每条结果的控件和坐标。
    # 此处验证格式和图像一致性，不判断识别文字或字段语义是否正确。
    # 使用 assert 实现检查；不能用 python -O 启动，否则检查会被优化掉。
    root=ET.fromstring(xml)
    labels={x.attrib['value'] for x in root.iter('Label')}
    controls={x.attrib['name']:x.tag.lower() for x in root.iter() if 'name' in x.attrib}
    assert root.find('.//Image').attrib['value']=='$image'
    transcription = next((x for x in root.iter('TextArea') if x.attrib.get('name') == 'transcription'), None)
    assert transcription is not None, 'Missing editable field-value control'
    assert transcription.attrib.get('toName') == 'image', 'Transcription must target the image regions'
    assert transcription.attrib.get('perRegion') == 'true', 'Transcription must be attached to each region'
    assert transcription.attrib.get('editable') == 'true', 'Transcription must be editable during review'
    assert transcription.attrib.get('displayMode') == 'region-list', 'Transcription must be visible in the region list'
    count=0
    for task in tasks:
        raw=base64.b64decode(task['data']['image'].split(',',1)[1],validate=True)
        assert hashlib.sha256(raw).hexdigest()==task['meta']['sha256'], 'Image checksum mismatch'
        with Image.open(io.BytesIO(raw)) as image:
            w,h=image.size
            assert image.getexif().get(274) in (None,1), 'Active EXIF rotation'
        regions={}
        sources = task.get('annotations', [])
        assert sources, 'Expected editable annotations; predictions are not accepted for this import contract'
        assert not task.get('predictions'), 'Do not mix predictions with editable annotations'
        for annotation in sources:
            for r in annotation['result']:
                assert r['to_name']=='image'
                assert controls[r['from_name']]==r['type']
                assert (r['original_width'],r['original_height'])==(w,h)
                v=r['value']
                assert all(math.isfinite(v[k]) for k in ['x','y','width','height'])
                assert v['x']>=0 and v['y']>=0 and v['width']>0 and v['height']>0
                assert v['x']+v['width']<=100.00001 and v['y']+v['height']<=100.00001
                if r['type']=='labels':
                    assert set(v['labels'])<=labels
                    count+=1
                if r['from_name']=='transcription':
                    text=v.get('text',[])
                    assert len(text)==1 and isinstance(text[0],str) and text[0].strip(), 'Missing field value'
                regions.setdefault(r['id'],set()).add(r['from_name'])
        assert all({'bbox','label','transcription'}<=r for r in regions.values()), 'Incomplete region'
    return {'tasks':len(tasks),'regions':count,'image_and_contract_checks':'passed'}

if __name__=='__main__':
    from pathlib import Path
    p=argparse.ArgumentParser()
    p.add_argument('input',type=Path)
    p.add_argument('config',type=Path)
    a=p.parse_args()
    print(json.dumps(validate(json.loads(a.input.read_text(encoding='utf-8')),a.config.read_text(encoding='utf-8'))))
