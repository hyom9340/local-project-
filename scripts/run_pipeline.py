"""无需参数即可从任意工作目录运行单张票据演示。"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    # 默认固定一张演示图；路径相对本文件定位，与 PyCharm 工作目录无关。
    # 每次创建独立时间戳目录，输入副本、标准图、预测和报告集中保存。
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, default=ROOT / 'demo/selected-input/ti-photo-13.jpg')
    parser.add_argument('--output-root', type=Path, default=ROOT / 'demo/pipeline-output')
    parser.add_argument('--limit', type=int, default=3, help='Maximum number of images to process')
    args = parser.parse_args()
    if args.limit < 1:
        parser.error('--limit must be positive')
    if not args.image.exists() or not (args.image.is_file() or args.image.is_dir()):
        parser.error(f'Image or folder not found: {args.image}')
    run = args.output_root.resolve() / datetime.now().strftime('run_%Y%m%d_%H%M%S_%f')
    source = run / 'input'
    source.mkdir(parents=True)
    inputs = [args.image] if args.image.is_file() else sorted(
        p for p in args.image.iterdir() if p.is_file() and p.suffix.lower() in {'.jpg', '.jpeg', '.png'})
    if not inputs:
        parser.error('Input folder contains no PNG/JPEG images')
    stems = [image.stem.casefold() for image in inputs]
    if len(stems) != len(set(stems)):
        parser.error('Input folder contains duplicate filename stems; rename files such as receipt.jpg and receipt.png')
    for image in inputs:
        shutil.copy2(image, source / image.name)
    normalized = run / 'normalized'
    annotations = run / 'annotations'
    env = dict(os.environ, PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK='True', PYTHONIOENCODING='utf-8')
    stages = [
        # 按顺序执行：标准化先确定坐标空间，OCR生成字段，最后校验导入合约。
        ('normalize', 'normalize_invoice_batch.py', [source, normalized, '--manifest', run / 'normalization.manifest.json', '--max-side', '1280']),
        ('ocr', 'run_keyfields_ocr.py', [normalized, '--output-dir', annotations, '--limit', str(args.limit)]),
        ('validate', 'validate_keyfields_import.py', [annotations / 'labelstudio_import.json', ROOT / 'label-studio/keyfields_label_config.xml']),
    ]
    report = {'input': str(args.image.resolve()), 'run': str(run), 'stages': [], 'status': 'running'}
    try:
        for name, script, parameters in stages:
            print(f'\n[{name}]', flush=True)
            subprocess.run([sys.executable, str(ROOT / 'scripts' / script), *map(str, parameters)], cwd=ROOT, env=env, check=True)
            # 子进程复用当前解释器；check=True 让非零退出立即中止下一阶段。
            report['stages'].append({'name': name, 'status': 'passed'})
        report['status'] = 'passed'
        print(f'\nCompleted. Results: {annotations}', flush=True)
    except Exception as error:
        report.update(status='failed', error=str(error))
        raise
    finally:
        # 成功或抛异常都保存运行报告；失败不会被记录为整体通过。
        (run / 'pipeline-report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
