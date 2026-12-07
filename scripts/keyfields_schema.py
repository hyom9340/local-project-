"""依据用户 Key Fields 要求定义字段契约。

字段是项目需求映射，不是独立税法判断。
单据号合并为一个字段；GST 金额与含税声明分别保存；商品明细按组重复。"""
# 当前字段契约：键用于代码和 JSON，值用于人可读说明。
# 修改键名需要同步 XML 模板、提取器和导出器；不能只修改显示文字。
FIELDS = {
    'document_type': 'Document type',
    'document_number': 'Document number / unique invoice number',
    'total_including_gst': 'Total cost including GST',
    'document_title': 'The words Tax Invoice',
    'seller_business_name': "Seller's business name",
    'seller_abn': "Seller's ABN",
    'date_of_issue': 'Date of issue',
    'line_items.description': 'Short description of what you sold',
    'line_items.quantity': 'Quantity',
    'line_items.cost': 'Cost including GST if applicable',
    'gst_amount': 'GST shown separately',
    'gst_included_statement': 'Statement that total price includes GST',
    'payment_due_date': 'Payment due date',
    'payment_options': 'Payment options',
    'buyer_identity_or_abn': "Buyer's identity or ABN (>= $1,000 column)",
    'taxable_sale_extent': 'Extent to which each sale is taxable (>= $1,000 column)',
}
# 全局字段按单据保存；商品字段按 item_group 重复出现。
GLOBAL_FIELDS = [key for key in FIELDS if not key.startswith('line_items.')]
ITEM_FIELDS = [key.split('.', 1)[1] for key in FIELDS if key.startswith('line_items.')]
VERSION = 'keyfields-20260908-v1'
