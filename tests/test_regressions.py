# 使用合成 OCR 框验证字段规则，不调用模型，也不衡量真实票据准确率。
# 测试关注曾出现的误判：员工名、日期、GST、包装重量和人工真值导出。
import os,sys,json,unittest
from pathlib import Path
os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK']='True'
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from run_keyfields_ocr import extract_fields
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
  self.assertEqual(next(f['text'] for f in fields if f['label']=='gst_amount'),'$100.00')
 def test_predictions_are_not_truth(self):
  self.assertEqual(convert([{'id':1,'predictions':[{'result':[]}],'annotations':[]}]),[])
 def test_package_weight_is_product_not_continuation(self):
  fields=extract_fields([line('YOGHURT NATURAL 2KG 16.00',10,50),line('Total $16.00',10,100)])
  self.assertTrue(any(f['label']=='line_items.description' and 'YOGHURT' in f['text'] for f in fields))
  self.assertFalse(any(f['label']=='line_items.quantity' for f in fields))
 def test_human_edited_value(self):
  task={'id':1,'annotations':[{'id':2,'result':[{'id':'a','from_name':'label','value':{'labels':['document_number']}},{'id':'a','from_name':'transcription','value':{'text':['CORRECTED']}}]}]}
  self.assertEqual(convert([task])[0]['fields']['document_number'],'CORRECTED')
unittest.main()
