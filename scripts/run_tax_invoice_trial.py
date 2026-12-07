"""历史税务票据 OCR 试验：生成 Label Studio 预测 JSON。

优先标注字段值区域，所有预测仍需人工检查。"""
from __future__ import annotations

import argparse
import json
import re
import uuid
from pathlib import Path

from PIL import Image

LABELS = [
    "document_type", "invoice_number", "seller_name", "seller_abn", "issue_date",
    "item_description", "quantity", "item_price", "gst_amount",
    "gst_included_statement", "total_amount", "payment_due_date", "payment_options",
]
CORE_LABELS = {"document_type", "seller_name", "seller_abn", "issue_date", "gst_amount", "total_amount"}
MONEY = re.compile(r"(?<!\w)(?:AUD\s*)?\$?\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})(?!\w)", re.I)
DATE = re.compile(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2})\b")
ABN = re.compile(r"\b(?:\d[\s-]*){11}\b")


def box_for_match(line: dict, match: re.Match) -> list[float]:
    # 按匹配字符串占整段文字的比例裁出子框，不是模型预测的逐字符坐标。
    """在 OCR 行框内部按字符位置估算子字符串矩形。"""
    x1, y1, x2, y2 = line["box"]
    text_len = max(len(line["text"]), 1)
    left = x1 + (x2 - x1) * match.start() / text_len
    right = x1 + (x2 - x1) * match.end() / text_len
    return [left, y1, right, y2]


def add(fields: list, label: str, text: str, box: list[float], score: float = 0.85):
    # 只添加旧标签集合内且文本非空的候选，统一输出字段证据结构。
    if label in LABELS and text.strip():
        fields.append({"label": label, "text": text.strip(), "box": box, "score": score})


def next_line(lines: list[dict], index: int, predicate=lambda _x: True):
    # 在后续候选中先选纵向距离最小者，再比较横向距离。
    # 没有最大搜索距离限制，因此属于宽松历史规则，不能保证语义配对正确。
    anchor = lines[index]
    choices = [x for x in lines[index + 1:] if x["y"] >= anchor["y"] and predicate(x)]
    return min(choices, key=lambda x: (x["y"] - anchor["y"], abs(x["x"] - anchor["x"])), default=None)


def extract(lines: list[dict]) -> list[dict]:
    # 旧字段提取器：顶部卖方/标题 → 标签值配对 → 商品 → 付款 → 去重。
    # 当前入口复用部分结果，不会原样采用这里全部旧字段判断。
    fields: list[dict] = []
    lowered = [x["text"].lower() for x in lines]

    # 根据发票标题识别类型，从顶部候选文字中选择卖方名称。
    for i, line in enumerate(lines[:12]):
        if re.search(r"\b(tax\s+invoice|invoice|receipt)\b", line["text"], re.I):
            m = re.search(r"\b(tax\s+invoice|invoice|receipt)\b", line["text"], re.I)
            add(fields, "document_type", m.group(), box_for_match(line, m), line["score"])
            # 单据标题后面的文字可能是 ABN 等其他标签，
            # 不能直接当单据号；编号必须具有明确的标题与分隔符。
            inv = re.search(r"(?:receipt|invoice)\s*(?:no\.?|number|#|:)\s*([A-Z0-9][A-Z0-9-]{2,})", line["text"], re.I)
            if inv:
                add(fields, "invoice_number", inv.group(1), box_for_match(line, inv), line["score"])
        if re.search(r"\bABN\b", line["text"], re.I):
            m = ABN.search(line["text"])
            if m:
                add(fields, "seller_abn", re.sub(r"\D", "", m.group()), box_for_match(line, m), line["score"])
    header = next((x for x in lines[:6] if not re.search(r"invoice|abn|logo", x["text"], re.I)), None)
    if header:
        add(fields, "seller_name", header["text"], header["box"], header["score"])

    # 匹配标题和值；值在其他行时，选择标题下方最近的有效候选。
    for i, line in enumerate(lines):
        text = line["text"]
        low = text.lower()
        if re.search(r"\b(issue\s+date|invoice\s+date|date)\b", low) and not re.search(r"due", low):
            m = DATE.search(text)
            value_line, value_match = (line, m) if m else (next_line(lines, i, lambda x: bool(DATE.search(x["text"]))), None)
            if value_line:
                value_match = value_match or DATE.search(value_line["text"])
                if value_match:
                    add(fields, "issue_date", value_match.group(), box_for_match(value_line, value_match), value_line["score"])
        if re.search(r"\b(payment\s+due|due\s+date)\b", low):
            m = DATE.search(text)
            value_line, value_match = (line, m) if m else (next_line(lines, i, lambda x: bool(DATE.search(x["text"]))), None)
            if value_line:
                value_match = value_match or DATE.search(value_line["text"])
                if value_match:
                    add(fields, "payment_due_date", value_match.group(), box_for_match(value_line, value_match), value_line["score"])
        if "gst included" in low or "includes gst" in low or "incl. gst" in low:
            add(fields, "gst_included_statement", text, line["box"], line["score"])
            money = MONEY.search(text)
            value_line = line if money else next_line(lines, i, lambda x: bool(MONEY.fullmatch(x["text"].replace(" ", ""))))
            value_match = money or (MONEY.search(value_line["text"]) if value_line else None)
            if value_line and value_match:
                add(fields, "gst_amount", value_match.group().replace(" ", ""), box_for_match(value_line, value_match), value_line["score"])
        elif re.search(r"\bgst\b|\btax\b", low) and not re.search(r"total", low):
            money = MONEY.search(text)
            if money:
                add(fields, "gst_amount", money.group().replace(" ", ""), box_for_match(line, money), line["score"])
        if (re.search(r"\b(grand\s+total|amount\s+due|total\s+for|total)\b", low)
                and not re.search(r"\bsub\s*total\b|\brounding\b|\bbalance\b|\btotal\s+items\b", low)
                and "gst included" not in low and "includes gst" not in low):
            money = MONEY.search(text)
            value_line, value_match = (line, money) if money else (next_line(lines, i, lambda x: bool(MONEY.search(x["text"]))), None)
            if value_line:
                value_match = value_match or MONEY.search(value_line["text"])
                if value_match:
                    add(fields, "total_amount", value_match.group().replace(" ", ""), box_for_match(value_line, value_match), value_line["score"])

    # 用首次总额位置约束商品区域，减少付款或找零金额
    # 被误标为商品价格的情况。
    total_y = min((line["y"] for line in lines if re.search(r"\b(grand\s+total|amount\s+due|total\s+for|total)\b", line["text"], re.I)), default=float("inf"))
    for line in lines:
        if line["y"] < total_y and MONEY.fullmatch(line["text"].replace(" ", "")):
            left = [x for x in lines if abs(x["y"] - line["y"]) < max(25, line["h"] * 0.8) and x["x"] < line["x"] - 80]
            if left:
                desc = max(left, key=lambda x: x["x"])
                if not re.search(r"total|gst|date|time|receipt|register|\bnet\b|purchase|cash|change|balance", desc["text"], re.I):
                    add(fields, "item_description", desc["text"], desc["box"], desc["score"])
                    add(fields, "item_price", line["text"], line["box"], line["score"])
        qty = re.search(r"\b\d+(?:\.\d+)?\s*(?:kg|g|x|pcs?|units?)\b", line["text"], re.I)
        if qty and not re.search(r"total", line["text"], re.I):
            add(fields, "quantity", qty.group(), box_for_match(line, qty), line["score"])

    # 付款区域：根据付款关键词收集付款方式与相关明细。
    payment_words = re.compile(r"\b(eft|cash|visa|mastercard|credit|debit|payid|bsb|account|bank|card|payment)\b", re.I)
    for line in lines:
        if payment_words.search(line["text"]):
            add(fields, "payment_options", line["text"], line["box"], line["score"])

    # 一张单据可能有多件商品；总额候选则优先保留
    # 阅读顺序中的第一个匹配结果，仍需人工核实其是否为最终总额。
    totals = [x for x in fields if x["label"] == "total_amount"]
    if totals:
        first_total = totals[0]
        fields = [x for x in fields if x["label"] != "total_amount"] + [first_total]

    # 按字段、文字和取整后的框坐标去重，保留不同位置的重复商品字段。
    seen, unique = set(), []
    for field in fields:
        key = (field["label"], field["text"], tuple(round(v) for v in field["box"]))
        if key not in seen:
            seen.add(key)
            unique.append(field)
    return unique


def to_results(fields: list[dict], width: int, height: int) -> list[dict]:
    # 将旧字段结果转换成 Label Studio 百分比区域；三条记录共用 region_id。
    results = []
    for field in fields:
        x1, y1, x2, y2 = field["box"]
        x, y = 100 * x1 / width, 100 * y1 / height
        w, h = 100 * (x2 - x1) / width, 100 * (y2 - y1) / height
        region_id = uuid.uuid4().hex[:10]
        base = {"x": x, "y": y, "width": w, "height": h, "rotation": 0}
        common = {"id": region_id, "to_name": "image", "original_width": width, "original_height": height,
                  "image_rotation": 0, "origin": "model", "score": round(float(field["score"]), 4)}
        results.extend([
            {**common, "from_name": "bbox", "type": "rectangle", "value": base},
            {**common, "from_name": "label", "type": "labels", "value": {**base, "labels": [field["label"]]}},
            {**common, "from_name": "transcription", "type": "textarea", "value": {**base, "text": [field["text"]]}},
        ])
    return results


def main():
    # 历史命令行入口，使用 data.ocr；不能直接假定兼容当前 $image 模板。
    # 回归测试也会导入字段辅助函数，
    # 因此只在实际 OCR 命令入口加载 PaddleOCR。
    from paddleocr import PaddleOCR
    parser = argparse.ArgumentParser()
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("tax_invoice_trial_predictions.json"))
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--field-set", choices=("core", "detailed"), default="detailed")
    args = parser.parse_args()
    images = sorted([p for p in args.input_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}])[:args.limit]
    if not images:
        raise SystemExit("No supported images found")
    # 运行前应将图片物理归正；关闭文档预处理，
    # 使输出框与输入图片保持相同坐标空间。
    ocr = PaddleOCR(
        lang="en",
        enable_mkldnn=False,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )
    tasks = []
    for image_path in images:
        result = next(iter(ocr.predict(str(image_path)))).json["res"]
        with Image.open(image_path) as image:
            width, height = image.size
        lines = []
        for text, score, box in zip(result["rec_texts"], result["rec_scores"], result["rec_boxes"]):
            x1, y1, x2, y2 = map(float, box)
            lines.append({"text": text, "score": score, "box": [x1, y1, x2, y2], "x": x1, "y": y1, "h": y2 - y1})
        lines.sort(key=lambda line: (line["y"], line["x"]))
        fields = extract(lines)
        if args.field_set == "core":
            fields = [field for field in fields if field["label"] in CORE_LABELS]
        tasks.append({
            "data": {"ocr": str(image_path)},
            "predictions": [{"model_version": "PaddleOCR-3.7-tax-invoice-trial", "score": 0.8,
                             "result": to_results(fields, width, height)}],
            "meta": {"recognized_fields": [{"label": f["label"], "text": f["text"]} for f in fields]},
        })
        print(f"{image_path.name}: {len(fields)} field predictions")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
