# 当前 Key Fields 映射（2026-09-10）

来源：用户在本次对话提供的两张截图。以下是工程字段映射，不是另外增加的税法结论。历史 22 栏位不作为当前标准。

| 截图原文 | 当前字段 |
|---|---|
| Document type | `document_type` |
| Document number；A unique invoice number | `document_number`（同一含义合并） |
| Cost of the item or service - total including GST | `total_including_gst` |
| The words "Tax Invoice" | `document_title` |
| Seller's business name | `seller_business_name` |
| Seller's ABN | `seller_abn` |
| Date of issue | `date_of_issue` |
| A short description of what you sold | `line_items.description` |
| Quantity | `line_items.quantity` |
| Cost (including GST if applicable) | `line_items.cost` |
| GST shown separately | `gst_amount` |
| Total price includes GST statement | `gst_included_statement` |
| Payment due date | `payment_due_date` |
| Payment options | `payment_options` |
| The buyer's identity or ABN | `buyer_identity_or_abn` |
| Extent to which each sale is taxable | `taxable_sale_extent` |

截图 >= $1,000 列继承前列字段，再增加买方身份/ABN、应税范围。所有标签都可供人工标注；算法不根据金额阈值删除图片上的可见证据。GST 金额与含税声明是截图同一要求的两种证据形式，不计算或伪造 GST。

## Azure 基线结果对齐

`KEY_FIELDS_FROM_DOWNLOADED_JSON.md` 汇总的 138 个 Azure 结果是外部基线 schema，不直接替换 Label Studio 标签。比较时采用以下映射：

| Azure 字段 | 当前字段 | 说明 |
|---|---|---|
| `total_cost` (number) | `total_including_gst` | 数值转文本比较，不伪造图片原文 |
| `gst` (number) | `gst_amount` | 仅采用单据明确显示的 GST，不由总额反推 |
| `date_of_expense` (date) | 待新增购买/支付日期 | 不能与 `date_of_issue` 合并 |
| `date_of_issue` (date) | `date_of_issue` | 保留原图日期字符串 |
| `line_items[].nature_of_expense` | `line_items.description` | 同一商品使用同一 `item_group` |
| `line_items[].total_item_cost` (number) | `line_items.cost` | 只比较同一商品组 |
| `line_items[].quantity` (number) | `line_items.quantity` | 包装规格不算购买数量 |
| `line_items[].service_extent` | 待新增逐商品服务范围 | 当前尚无独立标签 |
| `seller_business_name` / `seller_abn` | 同名字段 | 文本归一化后比较，ABN 保留空格 |
| `buyer_identity` | `buyer_identity_or_abn` | 买方地址仍需单独扩展 |
| `paid` (boolean) | 待新增付款状态 | 只能由 Paid 或零余额等证据确认 |

PaddleOCR 文本和 Label Studio transcription 始终是字符串；坐标、置信度、分组编号是数字。Azure 的 number/date/boolean/array/object 只在适配层解释。Azure 没有 `value*` 键只表示未记录值；当前 `field_status` 仍表示 OCR 候选框是否存在，人工审核后才能标记 `verified` 或 `confirmed_absent`。

## 标注约定

- 文本、ABN、日期、金额保留图片原文；不同日期和付款状态不互相替代。
- `document_title` 是文字证据；`document_type` 是类型字段。当前基线主要依赖明确标题，尚未完成无标题文档的视觉分类模型。
- 单据号合并为一个字段；商品按 `line_items` 重复分组。这两项是为截图要求选择的实现方式。
- `item_group` 是 UI 分组辅助控件，不是新增业务字段。
- `confirmed_absent` 是人工确认状态，不是新增业务字段。未经审核的 OCR 空值为 `not_detected_needs_review`。
- `meta.structured_output` 是导入时预标注快照；人工修改后必须使用原生 annotations 导出转换器。
- 明确不存在、看不清、算法漏检需要区分；当前 UI 支持人工确认不存在，其余保持未确认，不声称已自动完成缺失判定。

## 仍待确认

跨行买方身份的合并规则、逐商品应税范围的细粒度结构、多页单据关联、无标题类型推断、缺失/模糊/不适用的最终训练编码。
