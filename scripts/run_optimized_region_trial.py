"""历史区域与商品行 OCR 预标注；分组函数仍被当前入口复用。"""
from __future__ import annotations

import argparse
import json
import re
import uuid
from pathlib import Path

from PIL import Image, ImageDraw
from run_tax_invoice_trial import MONEY, box_for_match, extract


MONEY_FULL = re.compile(r"^(?:AUD\s*)?\$?\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})$", re.I)
TOTAL_WORDS = re.compile(r"\b(grand\s+total|amount\s+due|total\s+for|total)\b", re.I)
TOTAL_EXCLUDE = re.compile(r"sub\s*total|total\s+items|gst\s+included|rounding|balance", re.I)
PAYMENT_WORDS = re.compile(r"\b(eft|cash|visa|mastercard|credit|debit|payid|bsb|account|bank|card|payment)\b", re.I)
PAYMENT_METHOD = re.compile(r"\b(?:eft(?:pos)?|cash|visa|mastercard|debit\s+mastercard|credit\s+card|debit\s+card|payid)\b", re.I)
CONTINUATION = re.compile(r"(?:\b\d+(?:\.\d+)?\s*(?:kg|g)\b|\b\d+\s*@|\bnet\b|\$\s*\d+(?:\.\d+)?\s*/\s*kg)", re.I)
CORE = {"document_type", "invoice_number", "seller_name", "seller_abn", "issue_date", "payment_due_date"}
DETAIL = {"item_description", "quantity", "item_price", "gst_included_statement", "payment_options"}
COLORS = {
    "document_type": "#5B8FF9", "invoice_number": "#61DDAA", "seller_name": "#65789B",
    "seller_abn": "#F6BD16", "issue_date": "#7262FD", "payment_due_date": "#36CFC9",
    "gst_amount": "#FF99C3", "total_amount": "#FF3030", "items_region": "#00A3BF",
    "item_row": "#00D4AA", "payment_region": "#52C41A", "item_description": "#13C2C2",
    "quantity": "#9254DE", "item_price": "#FA8C16", "gst_included_statement": "#D3ADF7",
    "payment_options": "#52C41A",
}


def union_box(lines):
    # 取所有成员框的最小左上角和最大右下角，形成轴对齐包围框。
    return [min(x["box"][0] for x in lines), min(x["box"][1] for x in lines),
            max(x["box"][2] for x in lines), max(x["box"][3] for x in lines)]


def inside(box, region, padding=3):
    # 用候选框中心判断归属，padding 为边界容差；并非完整包含或 IoU 判断。
    """检查候选框中心是否落入指定审核区域。"""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return region[0] - padding <= cx <= region[2] + padding and region[1] - padding <= cy <= region[3] + padding


def add_region_details(fields, lines, item_groups, payment_rows):
    # 在商品/付款父区域内部筛选细字段，降低付款金额误作商品价格的风险。
    # 此函数服务旧标签体系；当前入口仅选取其中部分结果。
    detailed = extract(lines)
    item_boxes = [group["box"] for group in item_groups]
    payment_box = union_box([{"box": row["box"]} for row in payment_rows]) if payment_rows else None

    # 明确的全局声明不要求位于重复商品区域中。
    for candidate in detailed:
        if candidate["label"] == "gst_included_statement" and float(candidate["score"]) >= 0.90:
            fields.append(candidate)

    # 细字段候选的中心必须属于对应父区域，
    # 以减少现金和找零被误当商品信息。
    for candidate in detailed:
        label = candidate["label"]
        if label not in DETAIL:
            continue
        if label == "gst_included_statement":
            continue
        if label == "payment_options":
            continue
        if label in {"item_description", "item_price"}:
            # 描述和价格统一由下方的父商品行产生，
            # 以保留二者的一对一关系。
            continue
        if not any(inside(candidate["box"], region) for region in item_boxes):
            continue
        if label == "quantity":
            # 480G 等包装重量不应直接作为购买数量；还需
            # 重量计价上下文或明确的乘法表达式。
            text = candidate["text"]
            row_text = next((group["text"] for group in item_groups if inside(candidate["box"], group["box"])), "")
            if not ("@" in row_text or re.search(r"\b(?:net|each|x|pcs?|units?)\b", row_text, re.I)):
                continue
            if re.fullmatch(r"\d+\s*g", text, re.I) and "@" not in row_text:
                continue
        fields.append(candidate)

    # 仅保留付款方式词，排除掩码卡号、
    # 账户引用及付款方式标题。
    if payment_box:
        for row in payment_rows:
            for match in PAYMENT_METHOD.finditer(row["text"]):
                fields.append({"label": "payment_options", "text": match.group(),
                               "box": box_for_match(row, match), "score": row["score"]})

    # 当商品行中的描述和最终金额位于同一文字框，
    # 直接根据父商品行文字匹配位置，
    # 估算描述与金额的两个子框；这些仍是待审核预测。
    for group in item_groups:
        first_line = group["members"][0]
        match = list(MONEY.finditer(first_line["text"]))
        if not match:
            continue
        amount = match[-1]
        description = first_line["text"][:amount.start()].strip(" -:")
        if description and re.match(r"[A-Za-z]", description) and re.search(r"[A-Za-z]{2}", description):
            desc_box = box_for_match(first_line, re.match(r"[\s\S]{1," + str(amount.start()) + r"}", first_line["text"]))
            fields.append({"label": "item_description", "text": description, "box": desc_box, "score": first_line["score"]})
        fields.append({"label": "item_price", "text": amount.group().replace(" ", ""),
                       "box": box_for_match(first_line, amount), "score": first_line["score"]})


def group_rows(lines):
    # 根据 OCR 框纵向中心贪心聚类
    # 容差=max(10像素, 0.65×排序后中间字高)，避免依赖固定分辨率。
    # 每个框加入第一个满足容差的行，再更新行平均中心；不是最近行优化。
    # 最后按 x 排序拼文本。斜行、多栏和紧密行距可能造成误合并。
    heights = sorted(x["h"] for x in lines)
    median_h = heights[len(heights) // 2] if heights else 20
    tolerance = max(10, median_h * 0.65)
    rows = []
    for line in sorted(lines, key=lambda x: (x["cy"], x["x"])):
        target = next((r for r in rows if abs(r["cy"] - line["cy"]) <= tolerance), None)
        if target is None:
            rows.append({"cy": line["cy"], "lines": [line]})
        else:
            target["lines"].append(line)
            target["cy"] = sum(x["cy"] for x in target["lines"]) / len(target["lines"])
    for row in rows:
        row["lines"].sort(key=lambda x: x["x"])
        row["text"] = " ".join(x["text"] for x in row["lines"])
        row["box"] = union_box(row["lines"])
        row["score"] = min(float(x["score"]) for x in row["lines"])
    return sorted(rows, key=lambda r: r["cy"])


def row_money_cells(row):
    # 同时支持独立金额框和文字框内部金额；内部金额用字符比例估算子框。
    """返回金额单元，包括嵌在普通文字块中的金额。"""
    cells = []
    for line in row["lines"]:
        compact = line["text"].replace(" ", "")
        if MONEY_FULL.match(compact):
            cells.append(line)
            continue
        for match in MONEY.finditer(line["text"]):
            cells.append({**line, "text": match.group().replace(" ", ""), "box": box_for_match(line, match)})
    return cells


def conservative_fields(lines, strict_items=False):
    # 旧核心字段先按 OCR 分数>=0.90过滤，此阈值不是整个新流水线的统一阈值。
    # 找第一个符合总额规则的行作为商品区下边界，再筛选描述+金额行。
    # strict_items 收紧主商品行的续行判断，减少包装规格触发误排除。
    fields = [x for x in extract(lines) if x["label"] in CORE and float(x["score"]) >= 0.90]
    rows = group_rows(lines)

    total_rows = [r for r in rows if TOTAL_WORDS.search(r["text"]) and not TOTAL_EXCLUDE.search(r["text"])
                  and row_money_cells(r)]
    total_row = total_rows[0] if total_rows else None
    total_y = total_row["cy"] if total_row else float("inf")
    total_amount = None
    if total_row:
        money = row_money_cells(total_row)
        if money:
            value = money[-1]
            total_amount = value["text"].replace(" ", "")
            fields.append({"label": "total_amount", "text": total_amount, "box": value["box"], "score": value["score"]})

    # GST 候选需与明确 GST/TAX 标签同行，且其文本金额不同于总额。
    for row in rows:
        if re.search(r"\b(gst|tax)\b", row["text"], re.I):
            money = row_money_cells(row)
            if money and money[-1]["text"].replace(" ", "") != total_amount:
                value = money[-1]
                fields.append({"label": "gst_amount", "text": value["text"].replace(" ", ""),
                               "box": value["box"], "score": value["score"]})
                break

    # 商品候选应在总额上方，并包含右侧金额和有意义的左侧描述。
    primary_rows = []
    for index, row in enumerate(rows):
        is_continuation = CONTINUATION.search(row["text"]) and (not strict_items or re.match(r"^\s*\d+(?:\.\d+)?\s*(?:kg|g|@|x)\b", row["text"], re.I))
        if row["cy"] >= total_y or re.search(r"total|gst|tax|date|time|receipt|invoice|register|change|balance|rounding", row["text"], re.I) or PAYMENT_WORDS.search(row["text"]) or is_continuation:
            continue
        money = row_money_cells(row)
        words = [x for x in row["lines"] if not MONEY_FULL.match(x["text"].replace(" ", "")) and re.search(r"[A-Za-z]{2}", x["text"])]
        inline_description = any(
            (match := MONEY.search(x["text"])) and re.search(r"[A-Za-z]{2}", x["text"][:match.start()])
            for x in row["lines"]
        )
        separated_description = bool(money and words) and max(x["box"][2] for x in words) < max(x["box"][0] for x in money)
        if money and (separated_description or inline_description):
            primary_rows.append((index, row))

    # 将后续重量、数量或费率行合并到前一商品，
    # 例如数量乘单价或重量乘每公斤价格的表达式，
    # 避免仅因商品包含包装规格就把它标为购买数量。
    item_groups = []
    for pos, (index, row) in enumerate(primary_rows):
        next_index = primary_rows[pos + 1][0] if pos + 1 < len(primary_rows) else len(rows)
        # 续行最多搜到下一主商品行之前，遇到总额立即停止。
        # 续行需命中重量/数量/费率模式，且与已接纳成员的垂直间隔足够小。
        members = [row]
        for candidate in rows[index + 1:next_index]:
            if candidate["cy"] >= total_y:
                break
            gap = candidate["box"][1] - members[-1]["box"][3]
            if CONTINUATION.search(candidate["text"]) and gap <= max(45, (candidate["box"][3]-candidate["box"][1]) * 1.5):
                members.append(candidate)
        group = {"text": "\n".join(x["text"] for x in members), "box": union_box([{"box": x["box"]} for x in members]),
                 "score": min(x["score"] for x in members), "members": members}
        item_groups.append(group)
        fields.append({"label": "item_row", **group})
    if item_groups:
        fields.append({"label": "items_region", "text": "\n".join(r["text"] for r in item_groups),
                       "box": union_box([{"box": r["box"]} for r in item_groups]),
                       "score": min(r["score"] for r in item_groups)})

    payment_rows = [r for r in rows if r["cy"] > (total_y if total_row else 0) and PAYMENT_WORDS.search(r["text"])]
    if payment_rows:
        fields.append({"label": "payment_region", "text": "\n".join(r["text"] for r in payment_rows),
                       "box": union_box([{"box": r["box"]} for r in payment_rows]),
                       "score": min(r["score"] for r in payment_rows)})

    add_region_details(fields, lines, item_groups, payment_rows)

    seen, result = set(), []
    for f in fields:
        key = (f["label"], f["text"], tuple(round(v) for v in f["box"]))
        if key not in seen:
            seen.add(key); result.append(f)
    return result


def to_results(fields, width, height):
    # 历史导出格式：同一 ID 关联框、标签、文字；当前入口使用新版 to_results。
    out = []
    for f in fields:
        x1, y1, x2, y2 = f["box"]
        value = {"x": 100*x1/width, "y": 100*y1/height, "width": 100*(x2-x1)/width,
                 "height": 100*(y2-y1)/height, "rotation": 0}
        rid = uuid.uuid4().hex[:10]
        common = {"id": rid, "to_name": "image", "original_width": width, "original_height": height,
                  "image_rotation": 0, "origin": "model", "score": round(float(f["score"]), 4)}
        out += [{**common, "from_name": "bbox", "type": "rectangle", "value": value},
                {**common, "from_name": "label", "type": "labels", "value": {**value, "labels": [f["label"]]}},
                {**common, "from_name": "transcription", "type": "textarea", "value": {**value, "text": [f["text"]]}}]
    return out


def main():
    # 保留的旧区域试验入口；当前演示应使用 run_pipeline.py。
    # 本文件的 group_rows/conservative_fields 仍被当前字段算法调用。
    # 字段及分组函数应能被回归测试和离线导出工具独立导入，
    # 仅在执行模型识别入口时需要加载 OCR 库。
    from paddleocr import PaddleOCR
    ap = argparse.ArgumentParser()
    ap.add_argument("input_dir", type=Path)
    ap.add_argument("--output-dir", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=2)
    ap.add_argument("--start", type=int, default=0, help="Skip this many sorted input images")
    args = ap.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    preview_dir = args.output_dir / "previews"; preview_dir.mkdir(exist_ok=True)
    all_images = sorted((p for p in args.input_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}), key=lambda p: p.name)
    images = all_images[args.start:args.start + args.limit]
    ocr = PaddleOCR(lang="en", enable_mkldnn=False, use_doc_orientation_classify=False,
                    use_doc_unwarping=False, use_textline_orientation=False)
    tasks = []
    for path in images:
        res = next(iter(ocr.predict(str(path)))).json["res"]
        with Image.open(path) as src:
            image = src.convert("RGB"); width, height = image.size
        lines = []
        for text, score, box in zip(res["rec_texts"], res["rec_scores"], res["rec_boxes"]):
            x1, y1, x2, y2 = map(float, box)
            lines.append({"text": text, "score": float(score), "box": [x1,y1,x2,y2],
                          "x": x1, "y": y1, "h": y2-y1, "cy": (y1+y2)/2})
        fields = conservative_fields(lines)
        results = to_results(fields, width, height)
        tasks.append({"data": {"ocr": str(path)}, "predictions": [{"model_version": "PaddleOCR-region-row-v2",
                      "score": 0.9, "result": results}], "meta": {"recognized_fields":
                      [{"label": f["label"], "text": f["text"]} for f in fields]}})
        # 每张处理后保存检查点，以保留长时间 CPU 识别时已经完成的结果。
        checkpoint = args.output_dir / "optimized_checkpoint_labelstudio.json"
        checkpoint.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
        draw = ImageDraw.Draw(image)
        for f in fields:
            color = COLORS.get(f["label"], "white"); draw.rectangle(f["box"], outline=color, width=6)
            x1,y1,_,_ = f["box"]; draw.text((x1+3, max(0,y1-18)), f["label"], fill=color, stroke_width=2, stroke_fill="black")
        image.thumbnail((1200,1600)); image.save(preview_dir / f"{path.stem}-optimized.jpg", quality=92)
        summary = repr([(f["label"], f["text"]) for f in fields]).encode("ascii", "backslashreplace").decode("ascii")
        print(path.name, summary)
    out = args.output_dir / f"optimized_{len(tasks)}_labelstudio.json"
    out.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
