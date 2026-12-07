"""Compare Azure, native OCR rules, and GPT-5.6 against a declared reference set."""
from __future__ import annotations
import json, math, re
from pathlib import Path
from trial import value

ROOT = Path(__file__).resolve().parent
FIELDS = ["buyer_identity","date_of_expense","date_of_issue","document_number","document_type",
          "gst","is_total_cost_equal_to_or_higher_than_1000","line_items","paid","payment_due_date",
          "payment_options","seller_abn","seller_business_name","taxable_sale_extent","total_cost"]

def norm(v):
    if isinstance(v, dict): return {k:norm(x) for k,x in v.items() if k != "row_id"}
    if isinstance(v, list):
        vals=[norm(x) for x in v]
        return sorted(vals,key=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False))
    if isinstance(v, str): return re.sub(r"\s+"," ",v.strip().lower())
    return v

def equal(a,b):
    if isinstance(a,(int,float)) and not isinstance(a,bool) and isinstance(b,(int,float)) and not isinstance(b,bool):
        return math.isclose(float(a),float(b),rel_tol=1e-6,abs_tol=0.005)
    return norm(a)==norm(b)

def unwrap_gpt(v):
    if isinstance(v,dict) and "value" in v: return unwrap_gpt(v["value"])
    if isinstance(v,list): return [unwrap_gpt(x) for x in v]
    if isinstance(v,dict): return {k:unwrap_gpt(x) for k,x in v.items() if k!="row_id"}
    return v

def outcome(pred,truth):
    if pred is None and truth is None:return "tn"
    if pred is None:return "fn"
    if truth is None:return "fp"
    return "tp" if equal(pred,truth) else "wrong"

def metrics(counts):
    tp,fp,fn,tn=(counts.get(k,0) for k in ("tp","fp","fn","tn"))
    wrong=counts.get("wrong",0); fp+=wrong; fn+=wrong
    precision=tp/(tp+fp) if tp+fp else None; recall=tp/(tp+fn) if tp+fn else None
    f1=2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None
    accuracy=(tp+tn)/(tp+tn+fp+fn-wrong) if tp+tn+fp+fn-wrong else None
    return {"tp":tp,"fp":fp,"fn":fn,"tn":tn,"wrong_value":wrong,"accuracy":accuracy,
            "precision":precision,"recall":recall,"f1":f1}

def main():
    gt=json.loads((ROOT/"runs/evaluation_30/visual_verified_ground_truth.json").read_text(encoding="utf-8"))
    reference={x["document"]:x["verified_fields"] for x in gt["records"] if x.get("review_status")=="complete"}
    g=json.loads((ROOT/"runs/gpt56-vision-20260911/gpt56_results.json").read_text(encoding="utf-8"))
    gpt={x["document_id"]:{k:unwrap_gpt(v) for k,v in x["fields"].items()} for x in g["documents"]}
    local={}
    for p in (ROOT/"runs/native-ocr-rerun-20260911/local_raw").glob("*.json"):
        local[p.stem.rsplit("-p",1)[0]]=json.loads(p.read_text(encoding="utf-8"))["fields"]
    azure={}
    for p in (ROOT/"runs/initial/azure_raw").glob("*.json"):
        d=json.loads(p.read_text(encoding="utf-8")); fields=d["contents"][0]["fields"]
        azure[p.stem]={k:value(v) for k,v in fields.items()}
    overlap=sorted(set(reference)&set(gpt)&set(local)&set(azure))
    report={"reference_warning":gt["provenance"]["warning"],"independent_human_ground_truth":False,
            "scored_documents":overlap,"sample_count":len(overlap),"fields":FIELDS,"engines":{},"agreement":{}}
    for name,data in (("azure",azure),("native_ocr_rules",local),("gpt_5_6",gpt)):
        counts={}; by_field={f:{} for f in FIELDS}
        for doc in overlap:
            for f in FIELDS:
                o=outcome(data[doc].get(f),reference[doc].get(f)); counts[o]=counts.get(o,0)+1
                by_field[f][o]=by_field[f].get(o,0)+1
        report["engines"][name]={"overall":metrics(counts),"by_field":{f:metrics(c) for f,c in by_field.items()}}
    for doc in sorted(set(gpt)&set(local)&set(azure)):
        agreed=[]; conflicts=[]
        for f in FIELDS:
            vals=[azure[doc].get(f),local[doc].get(f),gpt[doc].get(f)]
            (agreed if equal(vals[0],vals[1]) and equal(vals[1],vals[2]) else conflicts).append(f)
        report["agreement"][doc]={"all_three_agreed":agreed,"conflicts":conflicts}
    out=ROOT/"runs/three-way-analysis-20260911"; out.mkdir(parents=True,exist_ok=True)
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    lines=["# 三种识别结果分析（临时代理评分）","",f"可评分重叠样本：{len(overlap)}（{', '.join(overlap)}）。","",
           "警告：参考集不是独立人工 ground truth，且部分 line_items 来自 Azure；以下数值不能作为正式模型准确率。","",
           "| 方案 | Accuracy | Precision | Recall | F1 |", "|---|---:|---:|---:|---:|"]
    for name in ("azure","native_ocr_rules","gpt_5_6"):
        m=report["engines"][name]["overall"]
        lines.append(f"| {name} | {m['accuracy']:.3f} | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} |")
    lines += ["","值错误按一次 FP 加一次 FN 计；0 和 false 不是缺失。正式评分需将 8 张图全部在 Label Studio 独立人工核验。"]
    (out/"REPORT.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"output":str(out),"sample_count":len(overlap),"metrics":{k:v["overall"] for k,v in report["engines"].items()}},ensure_ascii=False))

if __name__=="__main__": main()
