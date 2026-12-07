# 新版 Key Fields 按 EFTPOS 类别拆分

脚本：[`scripts/split_keyfields_by_eftpos_category.py`](scripts/split_keyfields_by_eftpos_category.py)

这个脚本用于读取新版 Key Fields 的结构化结果，并按照原文件名中的 EFTPOS 前缀分别输出。它只整理模型结果，不会把模型结果当作人工核验后的 ground truth。

## 输入

输入可以是单个 `structured_outputs.json`，也可以是包含多个 JSON 文件的目录。每条记录至少需要包含：

```json
{
  "source_name": "ti-photo-1.jpg",
  "structured_output": {},
  "field_status": {}
}
```

脚本还会保留以下可追溯信息：

- `source_path`
- `sha256`
- `width`
- `height`

## 分类规则

分类使用 `source_name` 的文件名前缀：

| 前缀 | 输出类别 |
|---|---|
| `b-` | `b` |
| `cc-` | `cc` |
| `r-` | `r` |
| `ti-` | `ti` |
| 其他 | `unsorted` |

例如：

```text
ti-photo-1.jpg  →  ti
cc-photo-4.jpg  →  cc
r-file-2.json   →  r
b-photo-1.jpg   →  b
```

## 运行方式

处理单个结果文件：

```powershell
python keyfields-update/scripts/split_keyfields_by_eftpos_category.py `
  keyfields-update/demo/pipeline-output/run_20260908_085318_326824/predictions/structured_outputs.json `
  keyfields-update/demo/split-keyfields
```

处理一个包含多个 JSON 结果的目录：

```powershell
python keyfields-update/scripts/split_keyfields_by_eftpos_category.py `
  <structured_outputs目录> `
  <输出目录>
```

## 输出结构

```text
输出目录/
├── summary.json
├── b/
│   ├── records.json
│   └── b-photo-1.json
├── cc/
│   ├── records.json
│   └── cc-photo-1.json
├── r/
│   ├── records.json
│   └── r-file-1.json
└── ti/
    ├── records.json
    └── ti-photo-1.json
```

每个单独文件会保留：

```json
{
  "source_name": "ti-photo-1.jpg",
  "category": "ti",
  "source_path": "...",
  "sha256": "...",
  "width": 960,
  "height": 1280,
  "structured_output": {
    "document_type": "Tax Invoice",
    "total_including_gst": "$38.11",
    "line_items": []
  },
  "field_status": {
    "total_including_gst": "detected_unreviewed",
    "payment_due_date": "not_detected_needs_review"
  },
  "ground_truth": false
}
```

## `field_status` 的含义

`field_status` 表示模型当前对字段的处理状态：

- `detected_unreviewed`：模型识别到了，尚未人工核验；
- `not_detected_needs_review`：模型没有识别到，需要人工查看原图；
- 其他状态应原样保留，不能被脚本自行改写。

`not_detected_needs_review` 不表示图片中一定没有该字段。只有人工在 Label Studio 中查看原图并提交 `confirmed_absent` 后，才能确认字段确实不存在。

## 与 ground truth 的关系

本脚本的输出属于模型结果整理或预标注：

```text
新版 Key Fields 结果
  → 本脚本按类别拆分
  → 生成 Label Studio predictions
  → 人工修改、补充和确认缺失字段
  → 导出 annotations
  → annotations 作为 ground truth
```

因此输出文件中的：

```json
"ground_truth": false
```

是有意保留的安全标记，防止后续评估时误把模型结果当成标准答案。
