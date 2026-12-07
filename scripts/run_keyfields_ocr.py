"""本地 OCR → 字段证据 → 可移植的 Label Studio 预标注。

未检出不代表字段不存在；保留原始 OCR、商品分组、图片哈希及预览供审核。"""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import os
import re
import uuid
from pathlib import Path
from PIL import Image, ImageDraw
from keyfields_schema import FIELDS, GLOBAL_FIELDS, ITEM_FIELDS, VERSION

MONEY = re.compile(r'(?<![\w.])(?:AUD\s*)?\$?\s*\d+(?:,\d{3})*\.\d{2}(?!\w)', re.I)
DATE = re.compile(r'\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2})\b')

def region(line, label, match=None, group_id=None):
    # 将 OCR 文字块转换成字段证据：label 是业务类型，group_id 是商品编号。
    # match 存在时只保留匹配值；使用最后一个捕获组，否则使用整个匹配。
    # 子框按字符比例估算，字符并非等宽，因此这里只是位置近似。
    box = list(line['box'])
    text = line['text']
    if match is not None:
        start, end = match.span(match.lastindex or 0)
        x1, _, x2, _ = box
        box[0] = x1 + (x2-x1)*start/max(1,len(text))
        box[2] = x1 + (x2-x1)*end/max(1,len(text))
        text = text[start:end]
    return dict(label=label, text=text.strip(), box=box,
                score=float(line['score']), group_id=group_id)

def extract_fields(lines):
    # 核心字段入口。lines 的每项必须含 text/box/score/x/y/h/cy。
    # 先复用旧提取器的卖方、付款和商品行，再用当前字段规则生成结果。
    # 此层是人工编写的启发式规则；OCR 置信度不等于字段分类正确概率。
    #将 OCR 文字判断为 ABN、日期、总额、商品等字段
    from run_optimized_region_trial import conservative_fields
    raw = conservative_fields(lines, strict_items=True)
    mapping = {'seller_name':'seller_business_name', 'payment_due_date':'payment_due_date',
               'payment_options':'payment_options', 'gst_included_statement':'gst_included_statement'}
    fields = []
    for old, new in mapping.items():
        candidates = [f for f in raw if f['label']==old]
        if old == 'seller_name':
            candidates = [f for f in candidates if not re.search(r'^(?:served|register|date|time|phone|tel|cashier)\b',f['text'],re.I)][:1]
        fields.extend({**f, 'label':new} for f in candidates)
    # 直接匹配可见证据，保留原文及 ABN 中的空格。
    for line in lines:
        text = line['text']
        if m := re.search(r'\b(tax\s+invoice|receipt|invoice|bill)\b',text,re.I):
            if not any(f['label']=='document_type' for f in fields):
                fields.append(region(line,'document_type',m))
            if m.group().lower().split() == ['tax','invoice']:
                fields.append(region(line,'document_title',m))
        if m := re.search(r'(?:invoice|receipt)\s*(?:no\.?|number|#|:)\s*([A-Z0-9][A-Z0-9/-]{2,})',text,re.I):
            fields.append(region(line,'document_number',m))
        if re.search(r'\bABN\b',text,re.I) and not re.search(r'buyer|recipient|customer',text,re.I):
            if m := re.search(r'\b(\d(?:[\s-]*\d){10})\b',text):
                fields.append(region(line,'seller_abn',m))
        if DATE.search(text) and not re.search(r'due|expir|delivery',text,re.I):
            if re.search(r'date|issued',text,re.I):
                fields.append(region(line,'date_of_issue',DATE.search(text)))
        if m := re.search(r'(?:buyer|recipient|bill\s+to|invoice\s+to)\s*:\s*(\S.*)',text,re.I):
            fields.append(region(line,'buyer_identity_or_abn',m))
        if re.search(r'(?:fully\s+taxable|\ball\b.*\btaxable\b|taxable\s+(?:sale|supply).*\d+\s*%)',text,re.I):
            fields.append(region(line,'taxable_sale_extent'))
    # 先扫描独立文字框，再扫描重建行，处理标题和值分框的情况。
    from run_optimized_region_trial import group_rows
    rows = group_rows(lines)
    # rows 是几何重建的物理行，可把分框的标签与金额拼接起来。
    # 后续仍保留原始 lines，能使用独立值框时优先使用原始坐标。
    # 同一物理行上标题和值分框时，使用值所在的文字框。
    for line in lines:
        if re.search(r'\bdate\b',line['text'],re.I) and not re.search(r'due|expir|delivery',line['text'],re.I):
            nearby = [v for v in lines if DATE.search(v['text']) and abs(v['cy']-line['cy']) < max(8,min(v['h'],line['h'])*0.5) and v['x']>=line['x']]
            if nearby and not any(f['label']=='date_of_issue' for f in fields):
                value=min(nearby,key=lambda v:v['x']-line['x'])
                fields.append(region(value,'date_of_issue',DATE.search(value['text'])))
        if re.search(r'\bGST\b',line['text'],re.I) and not MONEY.search(line['text']):
            nearby = [v for v in lines if MONEY.fullmatch(v['text'].strip()) and v['x']>line['box'][2] and abs(v['cy']-line['cy'])<max(6,min(v['h'],line['h'])*0.45)]
            if len(nearby)==1 and not any(f['label']=='gst_amount' for f in fields):
                fields.append(region(nearby[0],'gst_amount',MONEY.search(nearby[0]['text'])))
    for candidates in (lines, rows):
        # 先扫描原始框，再扫描整行；首次匹配的单值字段将被保留。
        # 总额没有全局候选评分或商品金额求和校验，复杂票据仍需复核。
        for line in candidates:
            text = line['text']
            money = list(MONEY.finditer(text))
            if not money:
                continue
            if (re.search(r'\b(?:grand\s+total|amount\s+due|total(?:\s+due)?)\b',text,re.I)
                and not re.search(r'sub\s*total|total\s+items|gst\s+included|includes\s+gst|balance|rounding',text,re.I)
                and not any(f['label']=='total_including_gst' for f in fields)):
                fields.append(region(line,'total_including_gst',money[-1]))
            if (re.search(r'\b(?:GST|tax)\s*[:$]?\s*(?:AUD\s*)?\$?\s*\d',text,re.I)
                and not re.search(r'tax\s+invoice|\btotal\b|sub\s*total',text,re.I)
                and not any(f['label']=='gst_amount' for f in fields)):
                fields.append(region(line,'gst_amount',money[-1]))
    # 以商品行为锚点，保证界面与导出结果保留商品归属。
    for n, row in enumerate(f for f in raw if f['label']=='item_row'):
        if re.search(r'\bitem\s+count\b|\bmember\s+savings\b|\bdiscount\b',row['text'],re.I):
            continue
        group = str(n+1)
        # 同一商品的描述、金额和数量共用此编号；过滤后编号可能不连续。
        first = row['members'][0]
        amounts = list(MONEY.finditer(first['text']))
        if not amounts:
            continue
        amount = amounts[-1]
        description = first['text'][:amount.start()].strip()
        if description:
            desc = re.match(r'.{1,'+str(amount.start())+r'}',first['text'])
            description_field=region(first,'line_items.description',desc,group)
            # 描述与最终金额若有独立文字框，优先使用真实框，
            # 避免按字符比例估算带来的定位误差。
            amount_cells=[cell for cell in first['lines'] if MONEY.fullmatch(cell['text'].strip())]
            # 从独立金额单元中取最右侧者作为成本；左侧非金额框组成描述。
            # 这是版式假设，多列单价/折扣布局可能需要专门规则。
            if amount_cells:
                cost_cell=max(amount_cells,key=lambda cell:cell['x'])
                desc_cells=[cell for cell in first['lines'] if cell['box'][2]<=cost_cell['x'] and not MONEY.fullmatch(cell['text'].strip())]
                if desc_cells:
                    description_field['text']=' '.join(cell['text'] for cell in desc_cells)
                    description_field['box']=[min(cell['box'][0] for cell in desc_cells),min(cell['box'][1] for cell in desc_cells),max(cell['box'][2] for cell in desc_cells),max(cell['box'][3] for cell in desc_cells)]
                cost_field=region(cost_cell,'line_items.cost',MONEY.search(cost_cell['text']),group)
            else:
                cost_field=region(first,'line_items.cost',amount,group)
            fields.append(description_field)
            fields.append(cost_field)
        for member in row['members']:
            # 数量必须带 @ 或 x $ 计价上下文，可包含 kg 和 NET。
            # 商品名中的单独 2KG 不满足该规则，避免把包装规格当购买数量。
            if m := re.search(r'\b(\d+(?:\.\d+)?\s*(?:kg|units?|pcs?)?)\s*(?:NET\s*)?(?:@|[xX]\s*\$)',member['text'],re.I):
                fields.append(region(member,'line_items.quantity',m,group))
                break
    # 单值字段只保留首次出现；付款方式和商品字段允许重复。
    unique, seen = [], set()
    for field in fields:
        key = (field['label'], field['text'],field.get('group_id')) if field['label'].startswith('line_items.') or field['label']=='payment_options' else field['label']
        if key not in seen:
            seen.add(key)
            unique.append(field)
    return unique

def structured(fields):
    # 生成便于阅读的字段字典；空字符串只表示未提取到，不能证明不存在。
    # 按 group_id 重建商品列表。此结果是 prediction 快照，不含后续人工修改。
    output = {k:'' for k in GLOBAL_FIELDS}
    groups = {}
    for f in fields:
        if f['label'].startswith('line_items.'):
            item = groups.setdefault(f['group_id'],{k:'' for k in ITEM_FIELDS})
            item[f['label'].split('.',1)[1]] = f['text']
        elif output[f['label']]:
            output[f['label']] += '; '+f['text']
        else:
            output[f['label']] = f['text']
    output['line_items'] = list(groups.values())
    return output

def to_results(fields,width,height):
    # Label Studio 使用图像宽高的百分比，而 OCR 使用像素坐标。
    # bbox、label、transcription 必须共享 ID；item_group 也附着在同一区域。
    # 严格拒绝越界框，防止错误坐标静默进入标注任务。
    results=[]
    for f in fields:
        x1,y1,x2,y2=f['box']
        if not (0<=x1<x2<=width and 0<=y1<y2<=height):
            raise ValueError('Field rectangle outside image: '+f['label'])
        value={'x':100*x1/width,'y':100*y1/height,'width':100*(x2-x1)/width,'height':100*(y2-y1)/height,'rotation':0}
        common={'id':uuid.uuid4().hex[:12],'to_name':'image','original_width':width,'original_height':height,'image_rotation':0,'score':f['score']}
        for control,typ,extra in [('bbox','rectangle',{}),('label','labels',{'labels':[f['label']]}),('transcription','textarea',{'text':[f['text']]})]:
            results.append({**common,'from_name':control,'type':typ,'value':{**value,**extra}})
        if f.get('group_id'):
            results.append({**common,'from_name':'item_group','type':'textarea','value':{**value,'text':[f['group_id']]}})
    return results

def main():
    # CLI 入口：解析输入目录和数量 → 加载模型 → 逐图预测 → 保存可审核产物。
    # 方向分类、去畸变和文字旋转关闭，以保持与已标准化图片相同的坐标系。
    p=argparse.ArgumentParser()
    p.add_argument('input_dir',type=Path)
    p.add_argument('--output-dir',required=True,type=Path)
    p.add_argument('--limit',type=int,default=3)
    args=p.parse_args()
    images=sorted((x for x in args.input_dir.iterdir() if x.is_file() and x.suffix.lower() in {'.png','.jpg','.jpeg'}),key=lambda x:[int(s) if s.isdigit() else s for s in re.split(r'(\d+)',x.name)])[:args.limit]
    if args.limit<1 or not images:
        p.error('Provide a positive limit and a folder containing images')
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for folder in ['previews','raw']:
        (args.output_dir/folder).mkdir(exist_ok=True)
    os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK','True')
    from paddleocr import PaddleOCR
    #初始化ocr
    ocr=PaddleOCR(lang='en',enable_mkldnn=False,use_doc_orientation_classify=False,use_doc_unwarping=False,use_textline_orientation=False)
    tasks=[]
    for path in images:
        with Image.open(path) as im:
            if im.getexif().get(274) not in (None,1):
                raise ValueError('Normalize image EXIF before OCR: '+str(path))
            image=im.convert('RGB')
        width,height=image.size
        response=next(iter(ocr.predict(str(path)))).json['res']
        # 检测模型定位文字，识别模型读出内容；以下 zip 配对文字/分数/矩形。
        # cy 是纵向中心，h 是高度，供下一阶段的同行判断使用。
        lines=[]
        for text,score,box in zip(response['rec_texts'],response['rec_scores'],response['rec_boxes']):
            a,b,c,d=map(float,box)
            lines.append(dict(text=text,score=float(score),box=[a,b,c,d],x=a,y=b,h=d-b,cy=(b+d)/2))
        lines.sort(key=lambda x:(x['y'],x['x']))
        fields=extract_fields(lines)
        raw=path.read_bytes()
        # 内嵌同一份图片字节，避免 Label Studio 误引用同名但不同版本的图。
        # SHA-256 用于合约校验；source_path 仅记录运行时来源位置。
        mime='image/png' if path.suffix.lower()=='.png' else 'image/jpeg'
        task={'data':{'image':'data:'+mime+';base64,'+base64.b64encode(raw).decode()},
              'predictions':[{'model_version':VERSION,'result':to_results(fields,width,height)}],
              'meta':{'source_name':path.name,'source_path':str(path.resolve()),'sha256':hashlib.sha256(raw).hexdigest(),'width':width,'height':height,
                      'structured_output':structured(fields),'field_status':{k:'detected_unreviewed' if any(f['label']==k for f in fields) else 'not_detected_needs_review' for k in FIELDS}}}
        tasks.append(task)
        (args.output_dir/'raw'/f'{path.stem}.json').write_text(json.dumps({'lines':lines,'fields':fields},ensure_ascii=False,indent=2),encoding='utf-8')
        draw=ImageDraw.Draw(image)
        for f in fields:
            color='#FF3030' if f['label']=='total_including_gst' else '#008BCC'
            draw.rectangle(f['box'],outline=color,width=3)
            draw.text((f['box'][0],max(0,f['box'][1]-12)),f['label'],fill=color,stroke_width=1,stroke_fill='white')
        image.save(args.output_dir/'previews'/f'{path.stem}.png')
        (args.output_dir/'labelstudio_import.json').write_text(json.dumps(tasks,ensure_ascii=False),encoding='utf-8')
        print(f'{path.name}: {len(lines)} OCR lines, {len(fields)} preannotated fields',flush=True)
    (args.output_dir/'structured_outputs.json').write_text(json.dumps([t['meta'] for t in tasks],ensure_ascii=False,indent=2),encoding='utf-8')
    print('Completed: '+str(args.output_dir/'labelstudio_import.json'))

if __name__=='__main__':
    main()
