"""Current user-defined 14-field contract. OCR text remains source evidence."""
from decimal import Decimal, InvalidOperation

FIELDS = {
    'document_number': 'Document number',
    'total_cost': 'Total cost',
    'seller_business_name': 'Seller business name',
    'date_of_expense': 'Date of expense',
    'date_of_issue': 'Date of issue',
    'line_items': 'Line items',
    'paid': 'Paid',
    'is_total_cost_equal_to_or_higher_than_1000': 'Is total cost equal to or higher than 1000',
    'seller_abn': 'Seller abn',
    'gst': 'Gst',
    'payment_due_date': 'Payment due date',
    'payment_options': 'Payment options',
    'buyer_identity': 'Buyer identity',
    'taxable_sale_extent': 'Taxable sale extent',
}
GLOBAL_FIELDS = [key for key in FIELDS if key != 'line_items']
VERSION = 'keyfields-20260912-v2'
THRESHOLD_FIELD = 'is_total_cost_equal_to_or_higher_than_1000'


def empty_fields():
    return {key: [] if key == 'line_items' else None if key in ('paid', THRESHOLD_FIELD) else '' for key in FIELDS}


def threshold_value(text):
    import re
    value = re.fullmatch(r'\s*(?:AUD\s*)?\$?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)\s*', text, re.I)
    if not value:
        return None
    try:
        return Decimal(value[1].replace(',', '')) >= Decimal('1000')
    except InvalidOperation:
        return None


def boolean_value(text):
    value = text.strip().lower()
    if value in ('true', 'yes', 'paid', 'paid in full', 'fully paid', 'payment received'):
        return True
    if value in ('false', 'no', 'unpaid', 'not paid', 'payment pending'):
        return False
    raise ValueError('Unrecognized boolean evidence: ' + text)


def assemble(fields):
    output = empty_fields()
    for field in fields:
        label, text = field['label'], field['text']
        if label not in FIELDS:
            raise ValueError('Unknown field: ' + label)
        if label == 'line_items':
            output[label].append(text)
        elif label in ('paid', THRESHOLD_FIELD):
            value = boolean_value(text)
            if output[label] is not None and output[label] != value:
                raise ValueError('Conflicting boolean evidence: ' + label)
            output[label] = value
        else:
            output[label] = (output[label] + '; ' + text) if output[label] else text
    derived = threshold_value(output['total_cost'])
    if derived is not None:
        if output[THRESHOLD_FIELD] is not None and output[THRESHOLD_FIELD] != derived:
            raise ValueError('Threshold contradicts total_cost')
        output[THRESHOLD_FIELD] = derived
    return output
