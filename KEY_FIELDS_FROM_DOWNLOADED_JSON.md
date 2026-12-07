# Key Fields Extracted from Azure JSON

Source directory: `C:\Users\James\Downloads\OneDrive_1_2026-9-10`

This document lists observed field names and types from `contents[].fields`. These are model outputs, not the analyzer schema: descriptions, requiredness, and permitted enum values cannot be recovered from them. Document type values below are observed predictions only. No PDF references are included.

## b

Files: 1

Observed document_type values: `bill` (1)

| Field path | Observed type | Observed value keys | Occurrences |
|---|---|---|---:|
| `buyer_identity` | string | (none observed) | 1 |
| `date_of_expense` | date | `valueDate` | 1 |
| `date_of_issue` | date | `valueDate` | 1 |
| `document_number` | string | `valueString` | 1 |
| `document_type` | array | `valueArray` | 1 |
| `document_type[]` | string | `valueString` | 1 |
| `gst` | number | `valueNumber` | 1 |
| `is_total_cost_equal_to_or_higher_than_1000` | boolean | `valueBoolean` | 1 |
| `line_items` | array | `valueArray` | 1 |
| `line_items[]` | object | `valueObject` | 4 |
| `line_items[].nature_of_expense` | string | `valueString` | 4 |
| `line_items[].quantity` | number | `valueNumber` | 4 |
| `line_items[].service_extent` | string | `valueString` | 4 |
| `line_items[].total_item_cost` | number | `valueNumber` | 4 |
| `paid` | boolean | `valueBoolean` | 1 |
| `payment_due_date` | date | (none observed) | 1 |
| `payment_options` | boolean | (none observed) | 1 |
| `seller_abn` | string | (none observed) | 1 |
| `seller_business_name` | string | `valueString` | 1 |
| `taxable_sale_extent` | number | `valueNumber` | 1 |
| `total_cost` | number | `valueNumber` | 1 |

## cc

Files: 10

Observed document_type values: `customer_copy` (5), `receipt` (5)

| Field path | Observed type | Observed value keys | Occurrences |
|---|---|---|---:|
| `buyer_identity` | string | `valueString` | 10 |
| `date_of_expense` | date | `valueDate` | 10 |
| `date_of_issue` | date | `valueDate` | 10 |
| `document_number` | string | `valueString` | 10 |
| `document_type` | array | `valueArray` | 10 |
| `document_type[]` | string | `valueString` | 10 |
| `gst` | number | `valueNumber` | 10 |
| `is_total_cost_equal_to_or_higher_than_1000` | boolean | `valueBoolean` | 10 |
| `line_items` | array | `valueArray` | 10 |
| `line_items[]` | object | `valueObject` | 9 |
| `line_items[].nature_of_expense` | string | `valueString` | 9 |
| `line_items[].quantity` | number | (none observed) | 9 |
| `line_items[].service_extent` | string | `valueString` | 9 |
| `line_items[].total_item_cost` | number | `valueNumber` | 9 |
| `paid` | boolean | `valueBoolean` | 10 |
| `payment_due_date` | date | (none observed) | 10 |
| `payment_options` | boolean | (none observed) | 10 |
| `seller_abn` | string | `valueString` | 10 |
| `seller_business_name` | string | `valueString` | 10 |
| `taxable_sale_extent` | number | `valueNumber` | 10 |
| `total_cost` | number | `valueNumber` | 10 |

## r

Files: 6

Observed document_type values: `customer_copy` (1), `receipt` (6)

| Field path | Observed type | Observed value keys | Occurrences |
|---|---|---|---:|
| `buyer_identity` | string | `valueString` | 6 |
| `date_of_expense` | date | `valueDate` | 6 |
| `date_of_issue` | date | `valueDate` | 6 |
| `document_number` | string | `valueString` | 6 |
| `document_type` | array | `valueArray` | 6 |
| `document_type[]` | string | `valueString` | 7 |
| `gst` | number | `valueNumber` | 6 |
| `is_total_cost_equal_to_or_higher_than_1000` | boolean | `valueBoolean` | 6 |
| `line_items` | array | `valueArray` | 6 |
| `line_items[]` | object | `valueObject` | 22 |
| `line_items[].nature_of_expense` | string | `valueString` | 22 |
| `line_items[].quantity` | number | `valueNumber` | 22 |
| `line_items[].service_extent` | string | `valueString` | 22 |
| `line_items[].total_item_cost` | number | `valueNumber` | 22 |
| `paid` | boolean | `valueBoolean` | 6 |
| `payment_due_date` | date | (none observed) | 6 |
| `payment_options` | boolean | (none observed) | 6 |
| `seller_abn` | string | `valueString` | 6 |
| `seller_business_name` | string | `valueString` | 6 |
| `taxable_sale_extent` | number | `valueNumber` | 6 |
| `total_cost` | number | `valueNumber` | 6 |

## ti

Files: 121

Observed document_type values: `bill` (3), `customer_copy` (5), `invoice` (8), `receipt` (84), `tax_invoice` (52)

| Field path | Observed type | Observed value keys | Occurrences |
|---|---|---|---:|
| `buyer_identity` | string | `valueString` | 121 |
| `date_of_expense` | date | `valueDate` | 121 |
| `date_of_issue` | date | `valueDate` | 121 |
| `document_number` | string | `valueString` | 121 |
| `document_type` | array | `valueArray` | 121 |
| `document_type[]` | string | `valueString` | 152 |
| `gst` | number | `valueNumber` | 121 |
| `is_total_cost_equal_to_or_higher_than_1000` | boolean | `valueBoolean` | 121 |
| `line_items` | array | `valueArray` | 121 |
| `line_items[]` | object | `valueObject` | 579 |
| `line_items[].nature_of_expense` | string | `valueString` | 579 |
| `line_items[].quantity` | number | `valueNumber` | 579 |
| `line_items[].service_extent` | string | `valueString` | 579 |
| `line_items[].total_item_cost` | number | `valueNumber` | 579 |
| `paid` | boolean | `valueBoolean` | 121 |
| `payment_due_date` | date | `valueDate` | 121 |
| `payment_options` | boolean | (none observed) | 121 |
| `seller_abn` | string | `valueString` | 121 |
| `seller_business_name` | string | `valueString` | 121 |
| `taxable_sale_extent` | number | `valueNumber` | 121 |
| `total_cost` | number | `valueNumber` | 121 |

## Comparison

Total files: 138.

Identical observed field paths and types across prefix groups: true.

Prefixes are filename groups, not verified document classifications. An absent value key means no value was recorded; it does not establish absence in the image. Values of 0 and false are valid values. Array child counts refer to elements, not documents.
