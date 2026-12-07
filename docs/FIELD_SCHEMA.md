# 当前字段契约（2026-09-12）

以用户提供的 14 个字段为准，版本 `keyfields-20260912-v2`。代码与 Label Studio 标签使用完全相同的字段名。

- `document_number`
- `total_cost`
- `seller_business_name`
- `date_of_expense`
- `date_of_issue`
- `line_items`
- `paid`
- `is_total_cost_equal_to_or_higher_than_1000`
- `seller_abn`
- `gst`
- `payment_due_date`
- `payment_options`
- `buyer_identity`
- `taxable_sale_extent`

## 值与标注规则

- `line_items` 是完整商品行的字符串列表，保留描述、数量和金额原文；每个商品行一个框，延续行随原分组合并。`item_group` 仅是辅助控件。
- `paid` 和 `is_total_cost_equal_to_or_higher_than_1000` 导出为 boolean；未知为 null。其他字段为 OCR 原文字符串，未检出为 ""。
- `paid` 仅根据明确的已付或未付文字判断；出现付款方式不代表已经付款。
- 阈值按明确的 `total_cost` 与 1000 比较，包含等于。预测框引用总额证据；导出时重新校验，人工修改总额造成阈值冲突时需一并修正或删除旧阈值标注。
- `date_of_expense` 依据 expense/purchase/transaction/payment date 等明确标题提取；`date_of_issue` 独立处理，不互相填充。
- `gst` 合并明确 GST 金额与含税声明，多段证据用分号连接，不根据总额反推税额。
- `buyer_identity` 替代 `buyer_identity_or_abn`；`total_cost` 替代 `total_including_gst`。
- `document_type`、`document_title` 和旧商品子字段不属于当前契约。
- `confirmed_absent` 必须由人工确认，未知字段或与已有值矛盾的缺失标记会被拒绝。
- 导入使用可编辑的 OCR 草稿 `annotations`，其 `meta.annotation_origin` 为 `ocr_draft_needs_review`。导出器只读取 annotations；仅在人工审核后导出用于训练，不使用 `meta.structured_output` 作为真值。

## 版本边界

历史 archive、旧 demo 输出和早期标准说明保留原始版本，不自动转换为新标注。历史提取器仍作为内部 OCR 分组实现使用，其内部旧标签不直接输出。
新任务使用 `label-studio/keyfields_label_config.xml`；旧标注不能直接套用新版模板，需重新生成并审核。此次代码修改不更改运行中的 Label Studio 项目。
