"""Combine PaddleOCR-v3 native observation, SAM rules, and Label Studio export.

Default mode is offline and uses the existing local OCR input. `--native-paddle`
calls the external PaddleOCR-v3.x observer and stores its output under this trial.
"""
from __future__ import annotations
import argparse, json, re, sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from row_rebuilder import rebuild_rows
from native_row_adapter import ordered_native_blocks
from run_keyfields_ocr import extract_fields

MONEY = re.compile(r"(?<![\w.])(?:AUD\s*)?\$?\s*\d+(?:,\d{3})*\.\d{2}(?!\w)", re.I)

def sam_total(rows: list[dict[str, Any]]) -> dict[str, Any]:
    labels=[]; money=[]
    for row in rows:
        text=row["text"]
        if re.search(r"\b(grand\s+total|amount\s+due|total)\b",text,re.I) and not re.search(r"sub\s*total|balance|change|rounding|tax",text,re.I): labels.append(row)
        found=MONEY.findall(text)
        for raw in found: money.append((row,raw))
    candidates=[]
    for label in labels:
        ly=(label['bbox'][1]+label['bbox'][3])/2
        nearby=[(row,raw) for row,raw in money if abs(((row['bbox'][1]+row['bbox'][3])/2)-ly)<=max(120,(label['bbox'][3]-label['bbox'][1])*3)]
        if nearby: candidates.append(min(nearby,key=lambda x:abs(((x[0]['bbox'][1]+x[0]['bbox'][3])/2)-ly)))
    if not candidates:
        return {"value": None, "row_id": None, "rule": "total-label-nearest-money", "status": "not_detected_needs_review"}
    row, raw = candidates[0]
    return {"value": float(raw.replace("$", "").replace(",", "").replace("AUD", "").strip()),
            "raw": raw, "row_id": row["row_id"], "rule": "total-label-nearest-money", "status": "detected_unreviewed"}

def normalize_ocr(raw: dict[str, Any]) -> list[dict[str, Any]]:
    lines=[]
    if raw.get("stages", {}).get("overall_ocr", {}).get("data"):
        raw = raw["stages"]["overall_ocr"]["data"]
    if raw.get("rec_texts"):
        raw = {"pages": [{"page_number": 1, "lines": [
            {"text": text, "confidence": score, "box": box}
            for text, score, box in zip(raw["rec_texts"], raw["rec_scores"], raw["rec_boxes"])
        ]}]}
    pages = raw.get("pages", [])
    if not pages and raw.get("lines"):
        pages = [{"page_number": 1, "lines": raw["lines"]}]
    for page in pages:
        for i,line in enumerate(page.get("lines", [])):
            box = line.get("box") or line.get("bbox")
            if not box:
                continue
            x1, y1, x2, y2 = map(float, box)
            confidence = line.get("confidence", line.get("score", 0.0))
            lines.append({"line_id": f"p{page.get('page_number', 1)}-l{i+1:04d}",
                          "text": line.get("text", ""), "confidence": confidence,
                          "score": float(confidence or 0.0), "box": [x1, y1, x2, y2],
                          "x": x1, "y": y1, "h": y2-y1, "cy": (y1+y2)/2})
    return lines

TARGET_FIELDS = [
    "document_type", "document_number", "total_cost", "seller_business_name",
    "date_of_expense", "date_of_issue", "paid",
    "is_total_cost_equal_to_or_higher_than_1000", "seller_abn", "gst",
    "payment_due_date", "payment_options", "buyer_identity", "taxable_sale_extent",
    "line_items.nature_of_expense", "line_items.total_item_cost", "line_items.quantity",
    "line_items.service_extent",
]
FIELD_MAP = {
    "total_including_gst": "total_cost", "line_items.description": "line_items.nature_of_expense",
    "line_items.cost": "line_items.total_item_cost", "gst_amount": "gst",
    "buyer_identity_or_abn": "buyer_identity",
}

# User-confirmed conditional field contract.  `document_type` is emitted for
# every document because it determines the applicable field set.
DOCUMENT_FIELDS = {
    "tax_invoice": {"document_number", "seller_business_name", "seller_abn", "date_of_issue",
                    "total_cost", "gst", "line_items", "buyer_identity", "taxable_sale_extent"},
    "invoice": {"document_number", "seller_business_name", "seller_abn", "date_of_issue",
                "total_cost", "line_items", "payment_due_date", "payment_options",
                "buyer_identity", "gst"},
    "receipt": {"document_number", "seller_business_name", "seller_abn", "date_of_expense",
                "total_cost", "gst", "line_items", "paid"},
    "customer_copy": {"seller_business_name", "date_of_expense", "total_cost",
                      "document_number", "paid"},
    "bill": {"document_number", "seller_business_name", "date_of_issue", "total_cost",
             "line_items", "payment_due_date", "payment_options", "buyer_identity", "gst"},
}

def classify_document(fields: list[dict[str, Any]]) -> str | None:
    evidence = " ".join(field["text"] for field in fields if field["label"] == "document_type")
    if re.search(r"tax\s+invoice", evidence, re.I):
        return "tax_invoice"
    if re.search(r"customer\s+copy|eftpos", evidence, re.I):
        return "customer_copy"
    if re.search(r"\breceipt\b", evidence, re.I):
        return "receipt"
    if re.search(r"\bbill\b", evidence, re.I):
        return "bill"
    if re.search(r"\binvoice\b", evidence, re.I):
        return "invoice"
    return None

def allowed_label(label: str, document_type: str | None) -> bool:
    if label == "document_type":
        return True
    allowed = DOCUMENT_FIELDS.get(document_type or "", set())
    return label.split(".", 1)[0] in allowed

def extract_complete_fields(lines: list[dict[str, Any]], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Adapt visual evidence to the user-supplied eftpos_slip_analyzer schema."""
    fields = []
    for field in extract_fields(lines):
        label = FIELD_MAP.get(field["label"], field["label"])
        if label in TARGET_FIELDS:
            fields.append({**field, "label": label})
    issue_date = next((field for field in fields if field["label"] == "date_of_issue"), None)
    if issue_date:
        fields.append({**issue_date, "label": "date_of_expense"})
    total = next((field for field in fields if field["label"] == "total_cost"), None)
    if total:
        numeric = float(re.sub(r"[^0-9.]", "", total["text"]))
        fields.append({**total, "label": "is_total_cost_equal_to_or_higher_than_1000",
                       "text": str(numeric >= 1000).lower(), "derived": True})
    paid_row = next((row for row in rows if re.search(r"\b(?:EFT|PURCHASE|APPROVED|PAID)\b", row["text"], re.I)), None)
    if paid_row:
        fields.append({"label": "paid", "text": "true", "box": paid_row["bbox"],
                       "score": min((float(x.get("score", 0)) for x in paid_row["lines"]), default=0),
                       "group_id": None, "derived": True})
    document_type = classify_document(fields)
    return [field for field in fields if allowed_label(field["label"], document_type)]

def _date(value: str) -> str | None:
    for pattern in ("%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, pattern).date().isoformat()
        except ValueError:
            pass
    return None

def typed_analyzer_output(fields: list[dict[str, Any]]) -> dict[str, Any]:
    """Emit the exact scalar/array/object shapes required by eftpos_slip_analyzer."""
    by_label: dict[str, list[dict[str, Any]]] = {name: [] for name in TARGET_FIELDS}
    for field in fields:
        by_label[field["label"]].append(field)
    first = lambda name: by_label[name][0]["text"] if by_label[name] else None
    money = lambda value: float(re.sub(r"[^0-9.]", "", value)) if value else None
    groups: dict[str, dict[str, Any]] = {}
    for label, values in by_label.items():
        if not label.startswith("line_items."):
            continue
        child = label.split(".", 1)[1]
        for value in values:
            item = groups.setdefault(str(value.get("group_id") or "unassigned"), {
                "nature_of_expense": None, "total_item_cost": None,
                "quantity": None, "service_extent": None,
            })
            item[child] = money(value["text"]) if child in {"total_item_cost", "quantity"} else value["text"]
    total = money(first("total_cost"))
    title = first("document_type") or ""
    document_type = classify_document(fields)
    output = {
        "document_type": [document_type] if document_type else [],
        "document_number": first("document_number"), "total_cost": total,
        "seller_business_name": first("seller_business_name"),
        "date_of_expense": _date(first("date_of_expense") or ""),
        "date_of_issue": _date(first("date_of_issue") or ""),
        "line_items": list(groups.values()), "paid": first("paid") == "true" if first("paid") else None,
        "is_total_cost_equal_to_or_higher_than_1000": total >= 1000 if total is not None else None,
        "seller_abn": first("seller_abn"), "gst": money(first("gst")),
        "payment_due_date": _date(first("payment_due_date") or ""),
        "payment_options": bool(by_label["payment_options"]),
        "buyer_identity": first("buyer_identity"), "taxable_sale_extent": None,
    }
    allowed = DOCUMENT_FIELDS.get(document_type or "", set())
    return {key: value for key, value in output.items() if key == "document_type" or key in allowed}

def run_local_rules(ocr_json: Path, output: Path) -> dict[str, Any]:
    raw=json.loads(ocr_json.read_text(encoding="utf-8")); lines=normalize_ocr(raw); rows=rebuild_rows(lines)
    extracted = extract_complete_fields(lines, rows)
    by_field = {name: [] for name in TARGET_FIELDS}
    for field in extracted:
        by_field[field["label"]].append({k: v for k, v in field.items() if k != "label"})
    document_type = classify_document(extracted)
    result={"source_engine":"local_ocr_rules","ground_truth":False,"ocr_lines":lines,"rows":rows,
            "fields":by_field,
            "typed_output": typed_analyzer_output(extracted),
            "document_type": document_type,
            "field_status":{name: "detected_unreviewed" if values else "not_detected_needs_review"
                            for name, values in by_field.items() if allowed_label(name, document_type)},
            "notes":["Rows are geometry-based; row_id is not proof of an item row.",
                     "Derived boolean and date fields require human review.",
                     "Rule output requires human review."]}
    output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    return result

def extract_native(image: Path, output: Path, paddle_root: Path) -> dict[str, Any]:
    sys.path.insert(0, str(paddle_root)); from app.pipeline.runner import run_native_observer
    result=run_native_observer(image, output / "paddle-native")
    result["trial_row_blocks"] = ordered_native_blocks(result)
    (output / "paddle_native_observer.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    overall=result.get("stages",{}).get("overall_ocr",{}).get("data",{})
    return result

def main():
    p=argparse.ArgumentParser(); p.add_argument("--ocr-json",type=Path); p.add_argument("--output",required=True,type=Path)
    p.add_argument("--image",type=Path); p.add_argument("--native-paddle",action="store_true")
    p.add_argument("--paddle-root",type=Path,default=Path(r"C:\Users\James\Downloads\ai-document-reading-PaddleOCR-v3.x\ai-document-reading-PaddleOCR-v3.x"))
    a=p.parse_args()
    if a.ocr_json: run_local_rules(a.ocr_json,a.output/"local_rules.json")
    if a.native_paddle:
        if not a.image: p.error("--image is required with --native-paddle")
        extract_native(a.image,a.output,a.paddle_root)
    print(a.output)
if __name__=="__main__": main()
