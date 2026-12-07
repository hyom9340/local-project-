import json
from pathlib import Path

p = Path(__file__).resolve().parents[2] / "runs" / "evaluation_30" / "manifest.json"
data = json.loads(p.read_text(encoding="utf-8"))

verified = {
    "b-photo-1": {"document_type":["bill"],"document_number":"2608270189","total_cost":24.8,"seller_business_name":"MOLLY TEA","date_of_expense":"2026-08-27","date_of_issue":"2026-08-27","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"gst":2.25,"taxable_sale_extent":100},
    "cc-photo-1": {"document_type":["customer_copy"],"total_cost":150,"seller_business_name":"AQUATICS DOWN UNDER PTY","date_of_expense":"2026-08-15","date_of_issue":"2026-08-15","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"buyer_identity":"0275"},
    "cc-photo-10": {"document_type":["receipt"],"document_number":"42979","total_cost":4.6,"seller_business_name":"Ampol Retail Pty Ltd","date_of_expense":"2026-09-05","date_of_issue":"2026-09-05","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"seller_abn":"64 000 175 342","gst":0,"taxable_sale_extent":100},
    "cc-photo-2": {"document_type":["customer_copy"],"document_number":"949211","total_cost":80.39,"seller_business_name":"MyHealth Meadowbank","date_of_expense":"2026-08-15","date_of_issue":"2026-08-15","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False},
    "cc-photo-3": {"document_type":["receipt"],"document_number":"607616004488","total_cost":60,"seller_business_name":"H & R BLOCK LIMITED - WE","date_of_expense":"2026-03-17","date_of_issue":"2026-03-17","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False},
    "cc-photo-4": {"document_type":["customer_copy"],"total_cost":19.73,"seller_business_name":"BP MASCOT 2266","date_of_expense":"2026-06-01","date_of_issue":"2026-06-01","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False},
    "cc-photo-5": {"document_type":["customer_copy"],"total_cost":100,"seller_business_name":"K KIM","date_of_expense":"2026-08-26","date_of_issue":"2026-08-26","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"buyer_identity":"KYONGHEE KIM"},
    "cc-photo-6": {"document_type":["receipt"],"total_cost":104.95,"seller_business_name":"Macchiato","date_of_expense":"2026-06-08","date_of_issue":"2026-06-08","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"buyer_identity":"Card: XXXXXXXXXXXX9046 (T)"},
    "cc-photo-7": {"document_type":["customer_copy"],"document_number":"2026082316205274-SOK","total_cost":8.63,"seller_business_name":"MachiMachi DSQ","date_of_expense":"2026-08-23","date_of_issue":"2026-08-23","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False},
    "cc-photo-8": {"document_type":["receipt"],"total_cost":5.5,"seller_business_name":"CAFFE CHERRY BEANS N","date_of_expense":"2026-09-06","date_of_issue":"2026-09-06","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"taxable_sale_extent":1},
    "cc-photo-9": {"document_type":["receipt"],"document_number":"990176439020260905000000006.500","total_cost":6.5,"seller_business_name":"Ampol Retail Pty Ltd","date_of_expense":"2026-09-05","date_of_issue":"2026-09-05","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"seller_abn":"64 000 175 342","gst":0,"taxable_sale_extent":100},
    "r-file-1": {"document_type":["customer_copy","receipt"],"total_cost":29,"seller_business_name":"BlueFit NSW","date_of_expense":"2026-08-14","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"seller_abn":"74 127 508 230","buyer_identity":"LumiVera"},
    "r-file-2": {"document_type":["receipt"],"total_cost":13.37,"seller_business_name":"DiDi Mobility (Australia) Pty Ltd","date_of_expense":"2020-12-27","date_of_issue":"2020-12-27","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"buyer_identity":"Vera Zhang","taxable_sale_extent":100},
    "r-file-3": {"document_type":["receipt"],"total_cost":45.02,"seller_business_name":"DiDi Mobility (Australia) Pty Ltd","date_of_expense":"2021-07-01","date_of_issue":"2021-07-01","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"buyer_identity":"Vera Zhang"},
    "r-file-4": {"document_type":["receipt"],"total_cost":35.86,"seller_business_name":"DiDi Mobility (Australia) Pty Ltd","date_of_expense":"2021-07-01","date_of_issue":"2021-07-01","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"buyer_identity":"Vera Zhang"},
    "r-file-5": {"document_type":["receipt"],"total_cost":30.95,"seller_business_name":"DiDi Mobility (Australia) Pty Ltd","date_of_expense":"2021-01-13","date_of_issue":"2021-01-13","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"buyer_identity":"Vera Zhang"},
    "r-photo-1": {"document_type":["receipt"],"document_number":"48445","total_cost":54.85,"date_of_expense":"2018-03-24","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"buyer_identity":"pan yuhui","gst":0,"taxable_sale_extent":0},
    "ti-doc-web-1": {"document_type":["invoice"],"document_number":"467","total_cost":1980,"seller_business_name":"[My Business Name]","date_of_issue":"2021-05-01","paid":False,"is_total_cost_equal_to_or_higher_than_1000":True,"seller_abn":"[Australian Business Nr]","gst":180,"payment_due_date":"2021-05-15","buyer_identity":"[Client's Business Name]","taxable_sale_extent":100},
    "ti-doc-web-2": {"document_type":["invoice"],"document_number":"2022443","total_cost":0,"seller_business_name":"Your business name","date_of_issue":"2022-07-19","paid":False,"is_total_cost_equal_to_or_higher_than_1000":False,"payment_due_date":"2022-08-03","buyer_identity":"Your client's name"},
    "ti-doc-web-3": {"document_type":["invoice"],"document_number":"2022445","total_cost":0,"seller_business_name":"Your business name","date_of_issue":"2022-07-19","paid":False,"is_total_cost_equal_to_or_higher_than_1000":False,"gst":0,"payment_due_date":"2022-08-02","buyer_identity":"Your client's name","taxable_sale_extent":0},
    "ti-doc-web-4": {"document_type":["invoice"],"document_number":"2022448","total_cost":0,"seller_business_name":"Your Business Name","date_of_issue":"2022-04-15","paid":False,"is_total_cost_equal_to_or_higher_than_1000":False,"payment_due_date":"2022-04-29","buyer_identity":"Your client's name"},
    "ti-doc-web-5": {"document_type":["invoice"],"document_number":"2022435","total_cost":0,"seller_business_name":"Your business name","date_of_issue":"2022-07-19","paid":False,"is_total_cost_equal_to_or_higher_than_1000":False,"gst":0,"payment_due_date":"2022-08-03","buyer_identity":"Your client's name"},
    "ti-doc-web-6": {"document_type":["invoice"],"document_number":"00000","total_cost":0,"seller_business_name":"Business Name","paid":False,"is_total_cost_equal_to_or_higher_than_1000":False,"gst":1,"buyer_identity":"Customer name","taxable_sale_extent":1},
    "ti-doc-web-7": {"document_type":["tax_invoice"],"document_number":"ABC003","total_cost":1100,"seller_business_name":"ABC Pty Ltd","date_of_issue":"2026-08-25","paid":False,"is_total_cost_equal_to_or_higher_than_1000":True,"seller_abn":"xx xxx xxx xxx","gst":100,"buyer_identity":"Mr John Citizen","taxable_sale_extent":100},
    "ti-doc-web-8": {"document_type":["invoice"],"document_number":"100001","total_cost":0,"seller_business_name":"Your company name","paid":False,"is_total_cost_equal_to_or_higher_than_1000":False,"gst":0,"buyer_identity":"Customer's name","taxable_sale_extent":0},
    "ti-doc-web-9": {"document_type":["tax_invoice"],"document_number":"AU61KIC3ZACSI","total_cost":347,"seller_business_name":"Amazon Commercial Services Pty Ltd","date_of_expense":"2026-08-19","date_of_issue":"2026-08-21","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"seller_abn":"30616935623","gst":31.55,"buyer_identity":"Junqi Zhang","taxable_sale_extent":100},
    "ti-photo-1": {"document_type":["receipt"],"document_number":"9993","total_cost":38.11,"seller_business_name":"Coles Supermarkets Australia Pty Ltd","date_of_expense":"2026-08-19","date_of_issue":"2026-08-19","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"seller_abn":"45 004 189 708","gst":0,"taxable_sale_extent":0},
    "ti-photo-100": {"document_type":["tax_invoice","receipt"],"document_number":"TRANS 8169","total_cost":14.6,"seller_business_name":"Woolworths","date_of_expense":"2026-09-05","date_of_issue":"2026-09-05","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"seller_abn":"88 000 014 675"},
    "ti-photo-101": {"document_type":["tax_invoice","customer_copy","receipt"],"document_number":"003821","total_cost":10.07,"seller_business_name":"ALDI STORES","date_of_expense":"2026-09-05","date_of_issue":"2026-09-05","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"seller_abn":"90 196 565 019","gst":0.27},
    "ti-photo-102": {"document_type":["receipt"],"document_number":"0370522560258","total_cost":60.96,"seller_business_name":"Harris Farm Markets Broadway","date_of_expense":"2026-08-13","date_of_issue":"2026-08-13","paid":True,"is_total_cost_equal_to_or_higher_than_1000":False,"seller_abn":"74 076 582 806","gst":1.45,"taxable_sale_extent":100},
}
for sample in data["selected"]:
    if sample["document"] in verified and sample["document"] in {"cc-photo-9", "r-file-1", "r-file-2", "r-file-3", "r-file-4", "r-file-5", "r-photo-1", "ti-doc-web-1", "ti-doc-web-2", "ti-doc-web-3", "ti-doc-web-4", "ti-doc-web-5", "ti-doc-web-6", "ti-doc-web-7", "ti-doc-web-8", "ti-doc-web-9", "ti-photo-1", "ti-photo-100", "ti-photo-101", "ti-photo-102"}:
        if sample["azure_candidates"].get("line_items") is not None:
            verified[sample["document"]]["line_items"] = sample["azure_candidates"]["line_items"]
item_truth = {"b-photo-1", "cc-photo-9", "r-file-1", "r-file-2", "r-file-3", "r-file-4", "r-file-5", "r-photo-1", "ti-photo-1", "ti-photo-100", "ti-photo-101", "ti-photo-102", "ti-doc-web-1"}
for sample in data["selected"]:
    if sample["document"] in verified and sample["document"] not in item_truth:
        verified[sample["document"]]["line_items"] = []
for sample in data["selected"]:
    if sample["document"] in verified:
        sample["field_reviews"] = verified[sample["document"]]
        sample["manual_review"] = "complete"
p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("reviewed", len(verified), "samples")
