# 使用合成 OCR 框验证字段规则，不调用模型，也不衡量真实票据准确率。
# 测试关注曾出现的误判：员工名、日期、GST、包装重量和人工真值导出。
import os,sys,json,unittest
from pathlib import Path
os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK']='True'
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from run_keyfields_ocr import extract_fields, structured, to_results
from keyfields_schema import FIELDS, THRESHOLD_FIELD
import xml.etree.ElementTree as ET
from export_reviewed_keyfields import convert

def line(text,x,y,w=250):
 # 构造固定高度和高 OCR 分数的文字框，隔离 OCR 噪声，只测试规则行为。
 return dict(text=text,score=.99,box=[x,y,x+w,y+15],x=x,y=y,h=15,cy=y+7.5)
class Regression(unittest.TestCase):
 # 每项用例只提供触发目标规则的必要数据；失败时名称说明回归类别。
 def test_missing_not_invented(self):
  self.assertEqual(extract_fields([]),[])
 def test_reject_staff_as_seller(self):
  self.assertFalse(any(f['label']=='seller_business_name' for f in extract_fields([line('Served By: ALICE',10,10)])))
 def test_abn_original(self):
  fields=extract_fields([line('ABN 12 345 678 901',10,10)])
  self.assertEqual(next(f['text'] for f in fields if f['label']=='seller_abn'),'12 345 678 901')
 def test_date_not_due(self):
  fields=extract_fields([line('Date:',10,50,40),line('19/08/2026',80,50,100),line('Due Date: 20/08/2026',10,80)])
  self.assertEqual(next(f['text'] for f in fields if f['label']=='date_of_issue'),'19/08/2026')
 def test_gst_not_total(self):
  fields=extract_fields([line('Total $1100.00',10,100),line('GST $100.00',10,120)])
  self.assertEqual(next(f['text'] for f in fields if f['label']=='gst'),'$100.00')
 def test_predictions_are_not_truth(self):
  self.assertEqual(convert([{'id':1,'predictions':[{'result':[]}],'annotations':[]}]),[])
 def test_package_weight_is_product_not_continuation(self):
  fields=extract_fields([line('YOGHURT NATURAL 2KG 16.00',10,50),line('Total $16.00',10,100)])
  self.assertTrue(any(f['label']=='line_items' and 'YOGHURT' in f['text'] for f in fields))
  self.assertFalse(any(f['label']=='line_items.quantity' for f in fields))
 def test_human_edited_value(self):
  task={'id':1,'annotations':[{'id':2,'result':[{'id':'a','from_name':'label','value':{'labels':['document_number']}},{'id':'a','from_name':'transcription','value':{'text':['CORRECTED']}}]}]}
  self.assertEqual(convert([task])[0]['fields']['document_number'],'CORRECTED')
 def test_contract_matches_template(self):
  root=ET.parse(Path(__file__).resolve().parents[1]/'label-studio/keyfields_label_config.xml')
  self.assertEqual(len(FIELDS),14)
  self.assertEqual(set(FIELDS),{x.attrib['value'] for x in root.iter('Label')})
  self.assertEqual(set(FIELDS),{x.attrib['value'] for x in root.iter('Choice')})
  self.assertEqual(list(structured([])),list(FIELDS))
  self.assertIsNone(structured([])['paid'])
  self.assertIsNone(structured([])[THRESHOLD_FIELD])
 def test_threshold_boundaries(self):
  for amount, expected in [('999.99',False),('1000.00',True),('1,100.00',True)]:
   result=structured(extract_fields([line('Total $'+amount,10,100)]))
   self.assertEqual(result[THRESHOLD_FIELD],expected)
 def test_separate_dates(self):
  result=structured(extract_fields([line('Issue Date 10/09/2026',10,50),line('Expense Date 11/09/2026',10,80),line('Due Date 20/09/2026',10,110)]))
  self.assertEqual(result['date_of_issue'],'10/09/2026')
  self.assertEqual(result['date_of_expense'],'11/09/2026')
 def test_paid_status(self):
  for value, expected in [('PAID',True),('NOT PAID',False),('UNPAID',False)]:
   self.assertEqual(structured(extract_fields([line(value,10,50)]))['paid'],expected)
 def test_reviewed_total_derives_threshold(self):
  fields=[dict(label='total_cost',text='$999.99',box=[10,10,100,30],score=.99)]
  task={'id':1,'annotations':[{'id':2,'result':to_results(fields,400,400)}]}
  self.assertFalse(convert([task])[0]['fields'][THRESHOLD_FIELD])
 def test_conflicting_threshold_rejected(self):
  fields=[dict(label=label,text=value,box=[10,10,100,30],score=.99) for label,value in [('total_cost','$999.99'),(THRESHOLD_FIELD,'true')]]
  task={'id':1,'annotations':[{'id':2,'result':to_results(fields,400,400)}]}
  with self.assertRaises(ValueError): convert([task])
 def test_repeated_items_roundtrip(self):
  fields=[dict(label='line_items',text=value,box=[10,10,100,30],score=.99,group_id=str(i)) for i,value in enumerate(['APPLE 2 @ $1.00 $2.00','MILK $3.00'])]
  task={'id':1,'annotations':[{'id':2,'result':to_results(fields,400,400)}]}
  self.assertEqual(convert([task])[0]['fields']['line_items'],['APPLE 2 @ $1.00 $2.00','MILK $3.00'])
 def test_unknown_absent_rejected(self):
  task={'id':1,'annotations':[{'id':2,'result':[{'from_name':'confirmed_absent','value':{'choices':['document_type']}}]}]}
  with self.assertRaises(ValueError): convert([task])

if __name__ == '__main__':
 unittest.main()

