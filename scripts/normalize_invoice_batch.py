"""生成物理归正、坐标一致的票据图片。

输出图片应统一用于 OCR、预览和 Label Studio。
清单记录原图与标准图的对应关系；两版图片之间不能直接复用坐标。"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageOps

SUPPORTED = {".jpg", ".jpeg", ".png"}


def digest(path: Path) -> str:
    # 对文件原始字节计算 SHA-256；文件名相同不代表图像内容相同。
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(source: Path, destination: Path, max_side: int) -> dict:
    # 按 EXIF 旋转物理像素，再转 RGB、等比例缩小并保存新文件。
    # 仅凭 EXIF 无法纠正没有方向标签的侧拍图，仍需人工检查物理方向。
    # 重编码会改变文件哈希；OCR 和导入必须使用这里产生的新文件。
    source_bytes = source.read_bytes()
    with Image.open(source) as original:
        source_size = original.size
        source_orientation = original.getexif().get(274)
        image = ImageOps.exif_transpose(original).convert("RGB")
        if max(image.size) > max_side:
            scale = max_side / max(image.size)
            image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
        # 不复制 EXIF 数据，因此输出 JPEG 不带活动方向标签。
        # PNG 输入仍保存为 PNG，其余使用兼容性较好的 JPEG。
        fmt = "PNG" if source.suffix.lower() == ".png" else "JPEG"
        save_args = {} if fmt == "PNG" else {"quality": 95, "subsampling": 0}
        image.save(destination, format=fmt, **save_args)
    with Image.open(destination) as written:
        output_orientation = written.getexif().get(274)
        output_size = written.size
    return {
        "source_name": source.name,
        "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "source_size": list(source_size),
        "source_exif_orientation": source_orientation,
        "normalized_name": destination.name,
        "normalized_sha256": digest(destination),
        "normalized_size": list(output_size),
        "normalized_exif_orientation": output_orientation,
    }


def main() -> None:
    # 批量处理 PNG/JPEG，并记录处理前后的尺寸、哈希与 EXIF。
    # manifest 用于追溯来源，不用于把旧坐标直接映射到新图。
    parser = argparse.ArgumentParser()
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--max-side", type=int, default=1280)
    args = parser.parse_args()
    if args.max_side < 1:
        parser.error("--max-side must be positive")
    files = sorted(p for p in args.input_dir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED)
    if not files:
        parser.error("input_dir contains no PNG/JPEG images")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    for source in files:
        destination = args.output_dir / source.name
        entries.append(normalize(source, destination, args.max_side))
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps({"version": 1, "images": entries}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Normalized {len(entries)} image(s): {args.output_dir}")


if __name__ == "__main__":
    main()
