# 三合一全链路实验报告

实验日期：2026-09-11

## 结论

独立副本中的三条能力已经形成可执行链路：新版 Azure JSON 可转换为 Label Studio predictions 并完成导入、编辑和导出回读；原本机 PaddleOCR 可以按新版 Azure keyfield 运行规则抽取；PaddleOCR-v3.x/Yuhui 分支可以输出版面与顺序证据，并通过 `block_id`/`row_id` 与字段候选关联。

所有自动结果均保持 `ground_truth: false`。只有人工完成 Label Studio 核验并提交的 annotation 才能进入后续 Precision、Recall 和 F1 评分。

## 字段合同

字段来自下载目录中 Azure JSON 的 `contents[].fields`，不是旧 PDF 字段：

`document_type`, `document_number`, `total_cost`, `seller_business_name`, `date_of_expense`, `date_of_issue`, `paid`, `is_total_cost_equal_to_or_higher_than_1000`, `seller_abn`, `gst`, `payment_due_date`, `payment_options`, `buyer_identity`, `taxable_sale_extent`, `line_items`。

明细字段为：`nature_of_expense`, `total_item_cost`, `quantity`, `service_extent`。

## 实际实验

### 小批量 Azure/本机 OCR/Label Studio

- 通过人工文档身份检查的样本：8 个页面。
- Azure predictions：8 个任务、8 份 prediction。
- 本机 OCR＋规则 predictions：8 个任务、8 份 prediction。
- Label Studio 隔离项目：project 5（Azure）与 project 6（本机）。
- 修改值、零值、false、null、polygon、文本及 `confirmed_absent` 后，两个项目均精确导出回读：`roundtrip_exact=true`。
- 该往返使用合成编辑验证数据合同，不是业务 ground truth。

### 三合一代表样本 `ti-photo-29`

- 使用的图片：`runs/initial/images/ti-photo-29-p1.png`。
- 本机 OCR：66 个文字块。
- 几何行重建：35 行，每行保留 `row_id`、`line_ids`、文字与 bbox。
- PaddleOCR-v3.x/PP-StructureV3 原生观察结果：199 个去重版面/文字块，保留 `block_id` 和原始记录。
- Azure `total_cost`：17.54。
- 本机规则 `total_cost`：17.54。
- 三方对照状态：`agreed`；这只表示预测一致，仍需人工确认。

## 产物

- `runs/initial/azure_tasks.json`：新版 Azure 字段预标注。
- `runs/initial/local_tasks.json`：本机 OCR＋规则预标注。
- `runs/initial/ls_roundtrip_report.json`：真实 Label Studio API 往返报告。
- `runs/full-chain-experiment/ti-photo-29/local_rules.json`：OCR、行重建和规则字段。
- `runs/full-chain-experiment/ti-photo-29/paddle_native_observer.json`：Yuhui/Paddle 原生版面证据。
- `runs/full-chain-experiment/ti-photo-29/three_way_comparison.json`：三方值、共识和冲突状态。

## 下一步人工验证

在隔离 Label Studio 项目中逐页核验 8 个样本，补齐错值、漏检、误检、坐标错误和明确缺失。导出 reviewed annotations 后才能计算真实 Precision、Recall 和 F1；当前不对未核验 prediction 报告准确率。

## 隔离性

新依赖安装在副本专用 `.venv-paddle-native`。原项目源码与配置哈希复核结果为 0 个变化。
