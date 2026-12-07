"""Independent Azure / local OCR rules trial. All writes stay under --output."""
import argparse, base64, hashlib, json, math, re, subprocess, sys
from pathlib import Path
from datetime import datetime
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
FIELDS = {'document_type':'array','document_number':'string','total_cost':'number',
 'seller_business_name':'string','date_of_expense':'date','date_of_issue':'date',
 'paid':'boolean','is_total_cost_equal_to_or_higher_than_1000':'boolean',
 'seller_abn':'string','gst':'number','payment_due_date':'date','payment_options':'boolean',
 'buyer_identity':'string','taxable_sale_extent':'number', 'line_items':'array'}
ITEMS={'nature_of_expense':'string','total_item_cost':'number','quantity':'number','service_extent':'string'}
LABELS=[k for k in FIELDS if k!='line_items']+['line_items.'+k for k in ITEMS]
MAP={'total_including_gst':'total_cost','gst_amount':'gst','buyer_identity_or_abn':'buyer_identity',
 'line_items.description':'line_items.nature_of_expense','line_items.cost':'line_items.total_item_cost'}

def save(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def value(node):
    typ=node.get('type')
    if typ=='array': return [value(x) for x in node.get('valueArray',[])] if 'valueArray' in node else None
    if typ=='object': return {k:value(v) for k,v in node.get('valueObject',{}).items()}
    return node.get({'string':'valueString','number':'valueNumber','date':'valueDate','boolean':'valueBoolean'}.get(typ,''))

def flatten(fields):
    for k,node in fields.items():
        if k=='line_items':
            for i,item in enumerate(node.get('valueArray',[])):
                for sub,n in item.get('valueObject',{}).items(): yield f'line_items.{sub}',str(i+1),n
        else: yield k,'',node

def sources(node):
    found=[]
    for match in re.finditer(r'D\(([^)]+)\)',node.get('source','')):
        nums=[float(x) for x in match.group(1).split(',')]
        if len(nums)!=9 or nums[0]!=int(nums[0]): raise ValueError('Invalid Azure source')
        found.append((int(nums[0]),[[nums[i],nums[i+1]] for i in range(1,9,2)]))
    for child in node.get('valueArray',[]): found.extend(sources(child))
    return found

def config():
    labels=''.join(f'<Label value="{x}"/>' for x in LABELS)
    choices=''.join(f'<Choice value="{x}"/>' for x in LABELS)
    return f'''<View><Header value="Trial predictions: verify against the image before submitting."/>
<Image name="image" value="$image"/>
<PolygonLabels name="field" toName="image">{labels}</PolygonLabels>
<TextArea name="transcription" toName="image" perRegion="true" editable="true"/>
<TextArea name="item_group" toName="image" perRegion="true" editable="true"/>
<Header value="Typed field values (JSON). Update this and region text consistently. Null means unresolved."/>
<TextArea name="typed_fields" toName="image" editable="true" rows="12"/>
<Header value="Fields confirmed absent on this page after inspection"/>
<Choices name="confirmed_absent" toName="image" choice="multiple">{choices}</Choices></View>'''

def task(image, doc, page, engine, values, evidence):
    from PIL import Image, ImageDraw
    im=Image.open(image); w,h=im.size
    if im.getexif().get(274) not in (None,1): raise ValueError('Active EXIF rotation')
    result=[{'from_name':'typed_fields','to_name':'image','type':'textarea','value':{'text':[json.dumps(values,ensure_ascii=False)]}}]
    draw=ImageDraw.Draw(im)
    for i,e in enumerate(evidence):
        pts=e['points']
        if any(not math.isfinite(v) or v<0 or v>100 for p in pts for v in p): raise ValueError('Out of bounds polygon')
        common={'id':f'region-{i}','to_name':'image','original_width':w,'original_height':h,'image_rotation':0}
        result.append({**common,'from_name':'field','type':'polygonlabels','value':{'points':pts,'polygonlabels':[e['field']]}})
        result.append({**common,'from_name':'transcription','type':'textarea','value':{'text':[e['text']]}})
        if e['group']: result.append({**common,'from_name':'item_group','type':'textarea','value':{'text':[e['group']]}})
        pix=[(x*w/100,y*h/100) for x,y in pts]; draw.line(pix+[pix[0]],fill='red',width=2)
    preview=image.parent.parent/'previews'/f'{doc}-p{page}-{engine}.png'; preview.parent.mkdir(exist_ok=True); im.save(preview)
    return {'data':{'image':'data:image/png;base64,'+base64.b64encode(image.read_bytes()).decode()},
      'meta':{'document_id':doc,'page':page,'engine':engine,'image_sha256':digest(image),'ground_truth':False,'evidence':evidence},
      'predictions':[{'model_version':engine,'result':result}]}

def prepare(args):
    import fitz
    from PIL import Image
    if args.output.exists(): raise ValueError('Use a new output directory')
    args.output.mkdir(parents=True)
    (args.output/'label_config.xml').write_text(config(),encoding='utf-8')
    candidates={}
    for root in args.images:
        for p in root.rglob('*'):
            if p.is_file() and p.suffix.lower() in {'.pdf','.png','.jpg','.jpeg'}: candidates.setdefault(p.stem,[]).append(p)
    selected=[]; blockers=[]; tasks=[]; counts={k:0 for k in ['b','cc','r','ti']}
    # Include a photograph and an electronic document where available.
    paths=sorted(args.azure.glob('*.json'),key=lambda p: ('photo' not in p.stem,int(re.search(r'(\d+)$',p.stem)[1]) if re.search(r'(\d+)$',p.stem) else 0))
    for path in paths:
        cat=path.stem.split('-')[0]
        if cat not in counts or counts[cat]>=args.limit: continue
        matches=candidates.get(path.stem,[])
        if len(matches)!=1:
            blockers.append({'document':path.stem,'reason':'missing or ambiguous original','matches':[str(p) for p in matches]}); continue
        original=matches[0]; d=json.loads(path.read_text(encoding='utf-8')); content=d['contents'][0]
        pages=content['pages']; prepared=[]
        try:
            pdf=fitz.open(original) if original.suffix.lower()=='.pdf' else None
            if pdf and len(pdf)!=len(pages): raise ValueError('PDF page count mismatch')
            for page in pages:
                n=page['pageNumber']; aw,ah=page['width'],page['height']
                if pdf:
                    p=pdf[n-1]
                    if abs(p.rect.width/p.rect.height-aw/ah)>0.02: raise ValueError('PDF aspect ratio mismatch')
                    pix=p.get_pixmap(matrix=fitz.Matrix(1280/max(p.rect.width,p.rect.height),1280/max(p.rect.width,p.rect.height)))
                    im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
                else:
                    im=Image.open(original)
                    if im.getexif().get(274) not in (None,1): raise ValueError('EXIF transform requires manual alignment verification')
                    if abs(im.width/im.height-aw/ah)>0.02: raise ValueError('Photo aspect ratio mismatch')
                    im=im.convert('RGB'); im.thumbnail((1280,1280))
                dest=args.output/'images'/f'{path.stem}-p{n}.png'; dest.parent.mkdir(exist_ok=True); im.save(dest)
                evidence=[]
                for label,group,node in flatten(content['fields']):
                    if label not in LABELS: raise ValueError('Unknown field '+label)
                    for pn,points in sources(node):
                        if pn==n:
                            evidence.append({'field':label,'group':group,'text':json.dumps(value(node),ensure_ascii=False),
                              'points':[[x/aw*100,y/ah*100] for x,y in points],'source':node.get('source'),
                              'confidence':node.get('confidence')})
                vals={k:value(v) for k,v in content['fields'].items()}
                # Document-level values are stored only on the first page.
                t=task(dest,path.stem,n,'azure',vals if n==pages[0]['pageNumber'] else {},evidence)
                t['meta']['typed_fields_scope']='document' if n==pages[0]['pageNumber'] else 'page'
                prepared.append(t)
            if pdf: pdf.close()
            tasks.extend(prepared); counts[cat]+=1
            save(args.output/'azure_raw'/path.name,d)
            selected.append({'document':path.stem,'category':cat,'original':str(original),'sha256':digest(original),
                             'pages':len(pages),'match_status':'dimensions_checked_content_review_pending'})
        except Exception as ex: blockers.append({'document':path.stem,'reason':str(ex)})
    save(args.output/'azure_tasks.json',tasks)
    save(args.output/'manifest.json',{'selected':selected,'blockers':blockers,'counts':counts})
    print('Prepared',len(tasks),'pages',counts,flush=True)

def cast(text,typ):
    if typ=='string': return text
    if typ=='array': return [text.lower().replace(' ','_')]
    if typ=='number':
        s=re.sub(r'^(?:AUD\s*)?\$\s*','',text.strip()).replace(',','')
        return float(s) if re.fullmatch(r'-?\d+(?:\.\d+)?',s) else None
    if typ=='date':
        for fmt in ['%d/%m/%Y','%d/%m/%y','%Y-%m-%d','%d-%m-%Y']:
            try: return datetime.strptime(text.strip(),fmt).date().isoformat()
            except ValueError: pass
    return None

def local(args):
    sys.path.insert(0,str(ROOT/'scripts'))
    from run_keyfields_ocr import extract_fields
    from paddleocr import PaddleOCR
    from PIL import Image
    ocr=PaddleOCR(lang='en',enable_mkldnn=False,use_doc_orientation_classify=False,use_doc_unwarping=False,use_textline_orientation=False)
    az=json.loads((args.output/'azure_tasks.json').read_text(encoding='utf-8')); out=[]
    for a in az:
        doc=a['meta']['document_id']; page=a['meta']['page']; image=args.output/'images'/f'{doc}-p{page}.png'
        response=next(iter(ocr.predict(str(image)))).json['res']; lines=[]
        for txt,score,box in zip(response['rec_texts'],response['rec_scores'],response['rec_boxes']):
            x,y,x2,y2=map(float,box); lines.append(dict(text=txt,score=float(score),box=[x,y,x2,y2],x=x,y=y,h=y2-y,cy=(y+y2)/2))
        lines.sort(key=lambda l:(l['y'],l['x'])); old=extract_fields(lines); vals={k:None for k in FIELDS}; vals['line_items']=[]
        w,h=Image.open(image).size; evidence=[]; groups={}
        for f in old:
            label=MAP.get(f['label'],f['label']); group=str(f.get('group_id') or '')
            if label not in LABELS: continue
            typ=ITEMS[label.split('.')[1]] if group and label.startswith('line_items.') else FIELDS.get(label)
            v=True if label=='payment_options' else cast(f['text'],typ)
            if v is None: continue
            if group:
                groups.setdefault(group,{k:None for k in ITEMS})[label.split('.')[1]]=v
            elif vals[label] is None: vals[label]=v
            x,y,x2,y2=f['box']
            evidence.append({'field':label,'group':group,'text':json.dumps(v,ensure_ascii=False),'raw_text':f['text'],
              'points':[[x/w*100,y/h*100],[x2/w*100,y/h*100],[x2/w*100,y2/h*100],[x/w*100,y2/h*100]],'confidence':f['score']})
        vals['line_items']=list(groups.values())
        if vals['total_cost'] is not None: vals['is_total_cost_equal_to_or_higher_than_1000']=vals['total_cost']>=1000
        for line in lines:
            if re.search(r'\bunpaid\b',line['text'],re.I): vals['paid']=False
            elif re.fullmatch(r'\s*paid\s*',line['text'],re.I) and vals['paid'] is None: vals['paid']=True
        t=task(image,doc,page,'local-rules',vals,evidence)
        t['meta']['typed_fields_scope']='page'; t['meta']['derivations']={'is_total_cost_equal_to_or_higher_than_1000':'total_cost >= 1000'}
        save(args.output/'local_raw'/f'{doc}-p{page}.json',{'lines':lines,'fields':vals,'evidence':evidence})
        out.append(t); save(args.output/'local_tasks.json',out)
        print(doc,page,len(evidence),'field regions',flush=True)

def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['prepare','local']); p.add_argument('--output',required=True,type=Path)
    p.add_argument('--azure',type=Path,default=Path(r'C:\Users\James\Downloads\OneDrive_1_2026-9-10'))
    p.add_argument('--images',nargs='+',type=Path,default=[Path(r'C:\Users\James\Downloads\OneDrive_1_2026-9-3')]); p.add_argument('--limit',type=int,default=3)
    args=p.parse_args(); (prepare if args.mode=='prepare' else local)(args)
if __name__=='__main__': main()
