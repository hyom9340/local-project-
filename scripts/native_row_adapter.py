"""Extract ordered text blocks from Paddle/Yuhui observer output."""
from __future__ import annotations
from typing import Any

def _walk(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values(): yield from _walk(child)
    elif isinstance(value, list):
        for child in value: yield from _walk(child)

def ordered_native_blocks(result: dict[str, Any]) -> list[dict[str, Any]]:
    candidates = []
    for obj in _walk(result):
        if not isinstance(obj, dict): continue
        text = obj.get("text") or obj.get("content") or obj.get("rec_text")
        box = obj.get("bbox") or obj.get("box") or obj.get("coordinate")
        if text and box: candidates.append((obj, str(text), box))
    seen, blocks = set(), []
    for obj, text, box in candidates:
        key = (text, repr(box))
        if key in seen: continue
        seen.add(key)
        blocks.append({"block_id": len(blocks) + 1, "text": text, "bbox": box, "source": obj})
    return blocks
