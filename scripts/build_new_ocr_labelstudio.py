"""Convert one new-OCR comparison run into an editable Label Studio task."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import uuid
from pathlib import Path

from PIL import Image, ImageDraw


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--local-rules", required=True, type=Path)
    parser.add_argument("--native", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()

    rules = json.loads(args.local_rules.read_text(encoding="utf-8"))
    native = json.loads(args.native.read_text(encoding="utf-8"))
    with Image.open(args.image) as image:
        width, height = image.size
        preview = image.convert("RGB")
    results = []
    typed = {"fields": rules["typed_output"], "field_status": rules["field_status"],
             "reconstructed_row_count": len(rules["rows"]),
             "native_stage_summaries": native.get("stage_summaries", [])}
    draw = ImageDraw.Draw(preview)
    colors = {}
    for label, values in rules["fields"].items():
        for field in values:
            x1, y1, x2, y2 = map(float, field["box"])
            if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
                raise ValueError(f"Field polygon outside image: {label}")
            points = [[x1/width*100, y1/height*100], [x2/width*100, y1/height*100],
                      [x2/width*100, y2/height*100], [x1/width*100, y2/height*100]]
            region_id = uuid.uuid4().hex[:12]
            common = {"id": region_id, "to_name": "image", "original_width": width,
                      "original_height": height, "image_rotation": 0,
                      "score": float(field.get("score", 0.0))}
            results.extend([
                {**common, "from_name": "field", "type": "polygonlabels",
                 "value": {"points": points, "polygonlabels": [label]}},
                {**common, "from_name": "transcription", "type": "textarea",
                 "value": {"text": [field["text"]]}},
            ])
            if field.get("group_id"):
                results.append({**common, "from_name": "item_group", "type": "textarea",
                                "value": {"text": [str(field["group_id"])]}})
            color = colors.setdefault(label, "#D83257" if label == "total_cost" else "#008BCC")
            draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
            draw.text((x1, max(0, y1-12)), label, fill=color, stroke_width=1, stroke_fill="white")
    results.insert(0, {"from_name": "typed_fields", "to_name": "image", "type": "textarea",
                       "value": {"text": [json.dumps(typed, ensure_ascii=False)]}})
    mime = "image/png" if args.image.suffix.lower() == ".png" else "image/jpeg"
    task = {
        "data": {
            "image": f"data:{mime};base64," + base64.b64encode(args.image.read_bytes()).decode()
        },
        "meta": {
            "document_id": args.image.stem,
            "engine": "new-ocr-sam-paddle-v3",
            "image_sha256": hashlib.sha256(args.image.read_bytes()).hexdigest(),
            "sha256": hashlib.sha256(args.image.read_bytes()).hexdigest(),
            "width": width,
            "height": height,
            "ground_truth": False,
            "predicted_field_region_count": sum(len(v) for v in rules["fields"].values()),
            "analyzer_schema": "eftpos_slip_analyzer",
        },
        "predictions": [{
            "model_version": "new-ocr-sam-paddle-v3",
            "result": results,
        }],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps([task], ensure_ascii=False, indent=2), encoding="utf-8")
    preview_path = args.preview or args.output.with_name("preview.png")
    preview.save(preview_path)
    print(args.output)


if __name__ == "__main__":
    main()
