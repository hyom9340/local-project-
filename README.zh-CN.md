# Tax Invoice OCR → Label Studio

[English README](README.md)

这是一个本地运行、人工审核优先的澳大利亚税务发票与收据关键字段提取项目。PaddleOCR 识别文字和坐标，规则提取器生成字段候选，再以**可编辑 annotations** 导入 Label Studio。审核人员可以修改字段标签、框和 value，之后再导出结构化结果。

仓库只包含代码和少量非敏感示例。票据原图、本地模型、Label Studio 数据库和运行产物均由 Git 忽略，不会被上传。

## 工作流

```text
票据图片
  → 物理像素标准化
  → PaddleOCR 文字与坐标
  → 14 字段提取与商品行分组
  → 可编辑 Label Studio annotations
  → 人工审核
  → 审核后的结构化导出
```

OCR、预览和 Label Studio 任务使用完全相同的图片字节。导入前校验器会检查图片哈希、EXIF 方向、尺寸、区域坐标、字段标签和可编辑的转录 value。

## 字段标准

当前共 14 个字段：

`document_number`、`total_cost`、`seller_business_name`、`date_of_expense`、`date_of_issue`、`line_items`、`paid`、`is_total_cost_equal_to_or_higher_than_1000`、`seller_abn`、`gst`、`payment_due_date`、`payment_options`、`buyer_identity`、`taxable_sale_extent`。

字段定义和审核规则见 [docs/FIELD_SCHEMA.md](docs/FIELD_SCHEMA.md)。Label Studio 模板见 [label-studio/keyfields_label_config.xml](label-studio/keyfields_label_config.xml)。

## 快速开始

使用 Python 3.10，创建 OCR 环境并安装锁定版本依赖：

```powershell
py -3.10 -m venv .venv-ocr
& .\.venv-ocr\Scripts\python.exe -m pip install -r requirements-ocr.lock.txt
```

运行内置单图流水线：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\run_pipeline.py
```

处理自定义目录：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\normalize_invoice_batch.py <输入目录> <标准化目录> --manifest <manifest.json>
& .\.venv-ocr\Scripts\python.exe .\scripts\run_keyfields_ocr.py <标准化目录> --output-dir <annotation目录> --limit 10
& .\.venv-ocr\Scripts\python.exe .\scripts\validate_keyfields_import.py <annotation目录>\labelstudio_import.json .\label-studio\keyfields_label_config.xml
```

输出的 `labelstudio_import.json` 使用顶层 `annotations`，不使用 `predictions`。每个区域在 Label Studio 的区域列表中都有可查看、可修改的 `transcription` value。

## Label Studio 审核

在克隆后的仓库中创建独立 Label Studio 环境。数据库、上传文件和媒体目录均被 Git 忽略，因此每位使用者都有独立的本地实例：

```powershell
py -3.10 -m venv .venv-labelstudio
& .\.venv-labelstudio\Scripts\python.exe -m pip install -r requirements-labelstudio.lock.txt
& .\demo\start_demo.ps1
```

1. 使用 `label-studio/keyfields_label_config.xml` 创建专用项目。
2. 在导入前检查生成的预览图。
3. 导入 `labelstudio_import.json`。
4. 在区域列表中修改字段标签、框和 value。只有检查整张票据后，才能将字段标记为缺失。
5. 导出审核后的 Label Studio 任务并转换：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\export_reviewed_keyfields.py <label-studio导出文件.json> <审核字段.json>
```

导入的 annotation 是 OCR 草稿，带有 `meta.annotation_origin: ocr_draft_needs_review`。在人工审核前，不能将它作为训练真值。

## 目录结构

| 路径 | 用途 |
| --- | --- |
| `scripts/run_pipeline.py` | 单图标准化、OCR、annotation 生成与校验 |
| `scripts/run_keyfields_ocr.py` | OCR 结果提取与 Label Studio annotation 生成 |
| `scripts/normalize_invoice_batch.py` | 图片标准化与 manifest 生成 |
| `scripts/validate_keyfields_import.py` | 导入契约校验 |
| `scripts/export_reviewed_keyfields.py` | 审核 annotation 的结构化导出 |
| `scripts/keyfields_schema.py` | 版本化 14 字段契约 |
| `label-studio/` | Label Studio 模板 |
| `tests/` | 确定性提取与契约测试 |
| `docs/` | 字段说明和设计文档 |
| `scripts/legacy/`、`archive/` | 历史资料，不属于当前运行路径 |

## 验证

运行回归测试：

```powershell
& .\.venv-ocr\Scripts\python.exe .\tests\test_regressions.py
```

测试覆盖字段与模板一致性、可编辑 value、GST 和日期规则、商品行分组、布尔字段、1000 阈值以及审核结果导出。

## 限制

这是人工参与的 OCR 基线，而不是训练完成的会计或税务决策系统。OCR 文字、商品分组和字段候选都可能出错。用于训练数据或会计证据前，必须人工审核每一条 annotation。
