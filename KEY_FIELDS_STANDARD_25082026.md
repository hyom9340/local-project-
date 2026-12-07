# Key Fields 标准（按所提供 PDF 整理）

来源：`C:\Users\James\Downloads\key-fields_25082026.pdf`，共 3 页。文件名日期为 2026-08-25，PDF 页眉显示 `key-fields.md`、2026-08-26。

本文是该 PDF 的中文整理，保留原文的文档分类、用途、金额条件及待定项。金额门槛为原文转录，未在此重新核实为现行税务规定。本文不定义程序字段名、JSON 类型或脚本行为。

## 1. 所有文档的通用要求

| 编号 | 字段或要求 | 原文 |
|---|---|---|
| 1 | 文档类型：根据标题或推断确定 | Document type - by title or inferred |
| 2 | 文档编号 | Document number |
| 3 | 商品或服务总费用，包含 GST | Cost of the item or service - total including GST |
| 4 | 算法应能够判断某个关键字段在文档中不存在 | The algorithm should be able to tell if a key field does not exists on the document. |

第 4 项是能力要求，不是某个固定业务字段；原文没有规定具体状态枚举。

## 2. Tax invoice / Bill：税务发票／账单

以下三列是原文按用途划分的要求。空白处表示原表该单元格未列内容，不自动表示“不适用”。

| 原表编号 | 个人所得税扣除 | 企业 GST 进项税抵扣：含 GST 金额 < $1,000 | 企业 GST 进项税抵扣：含 GST 金额 >= $1,000 |
|---|---|---|---|
| 1 | 供应商名称 | 文档标题含 “Tax Invoice” | 包含前一列的全部要求 |
| 2 | 购买或支付该费用的日期 | GST / Tax / Taxes：明确税额，或注明 “Total price includes GST” 时总价的 1/11 | 每个明细行包含的 GST |
| 3 | 书面凭证制作日期 | “Paid” 印章或余额为零 | 通过 “Total price includes GST” 明确标识销售全部应税 |
| 4 | 费用性质 | 卖方 ABN | 买方身份或 ABN |
| 5 | 商品或服务费用 | 发票上每项销售的应税程度，可由 “Total price includes GST” 支持 | 买方地址 |
| 6 | — | 卖方身份 | 商品数量或提供服务的范围／程度 |
| 7 | — | 发票开具日期 | — |
| 8 | 已付款或未付款 | 已付款或未付款 | 已付款或未付款 |

表格跨越 PDF 第 1、2 页，已合并。企业 >= $1,000 一列明确继承 < $1,000 一列；原文未写明企业列继承个人列。

需要分别保留的概念：

- 购买／付款日期与书面凭证制作／发票开具日期。
- 总金额、商品／服务费用与逐行 GST。
- 税额与“总价包含 GST”的文字证据。
- 卖方身份、卖方 ABN、买方身份／ABN与买方地址。
- 付款状态与支持该状态的 “Paid” 印章／零余额证据。

## 3. Receipt：收据

### 3.1 个人所得税扣除

原文适用条件：总工作相关费用 < $300；总工作相关费用 >= $300 时，适用 tax invoice 的 key fields。

| 编号 | 字段 |
|---|---|
| 1 | 供应商名称 |
| 2 | 书面凭证制作日期／购买或支付费用日期 |
| 3 | 费用性质：有时位于 “description” 标题下，通常包含商品及价格 |
| 4 | 商品或服务费用 |

### 3.2 企业 GST 进项税抵扣

原文适用条件：< $82.5；申报 >= $82.5 时需要 tax invoice。

字段要求：包含上一列，即上述个人收据列的全部字段。

## 4. Bank / credit card statement：银行／信用卡对账单

原表按以下用途列出条件：

| 用途 | 原文条件 |
|---|---|
| 个人所得税扣除 | 总工作相关费用 >= $300；申报 $300 或以下不要求书面凭证 |
| 企业 GST 进项税抵扣 | < $82.5 |
| 企业申报 >= $82.5 | 需要 tax invoice |

对账单文档级字段：

| 编号 | 字段 |
|---|---|
| 1 | 对账单起始日期（Statement start date） |
| 2 | 对账单结束日期（Statement end date） |

版式说明：原表这两个字段位于个人列，企业列对应单元格为空；本文不额外补出企业列要求。

### 4.1 银行对账单交易明细字段

| 编号 | 字段 | 原文 |
|---|---|---|
| 1 | 供应商／交易对手名称 | Name of the supplier/counterparty |
| 2 | 交易日期 | Date of the transaction |
| 3 | 借方或贷方 | Debit or credit |
| 4 | 支付／收取的总金额 | The total amount paid/received |
| 5 | 币种 | Currency |
| 6 | 费用性质／描述 | Nature of the expense/Description |
| 7 | 交易后的余额 | Balance after the transaction |
| 8 | 银行交易参考号 | Bank transaction reference |
| 9 | 证明价格包含 GST 的合理依据 | A reasonable basis showing that GST was included in the price - perhaps to remove |

第 9 项在原文中注明 “perhaps to remove”（可能删除），应保留为待确认项。

## 5. 原文范围与待确认事项

- 分类遵循本 PDF：Tax invoice / Bill、Receipt、Bank / credit card statement，以及银行交易明细。PDF 没有按 `b / cc / r / ti` 文件名前缀定义标准。
- PDF 没有单独列出 EFTPOS customer copy 的字段要求；信用卡刷卡凭证不应仅因名称含 card 就自动归入信用卡对账单。
- 原文没有提供 JSON 字段名、数据类型、字段必填规则或缺失状态枚举，需要另行制定实现映射。
- Receipt 部分使用 < $300 / >= $300，而对账单个人列同时写了 >= $300 与 “$300 or less”；恰好 $300 的表述需要确认，本文保留原文差异。
- GST 的 1/11 表述和应税程度相关语句按原文保留；实现时应区分原文直接出现的值与计算／推断值。

## 6. 原文参考资料名称

1. ATO - Individuals and Families - Rental Expenses
2. ATO - Businesses and Organisations - Tax Invoices
3. ATO - Individuals and Families - Records you need to keep
4. ATO - Individual's Work Related Expenses - Practice Statement Law Administration
5. ATO - Work-Related Expense
