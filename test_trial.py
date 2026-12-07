import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / 'scripts'))
from trial import value,sources,cast
from export_trial_annotations import validate,convert
from combine_three_way import combine

class ContractTests(unittest.TestCase):
    def test_zero_false_missing(self):
        self.assertEqual(value({'type':'number','valueNumber':0}),0)
        self.assertIs(value({'type':'boolean','valueBoolean':False}),False)
        self.assertIsNone(value({'type':'boolean','confidence':.99}))
    def test_multiple_regions_pages(self):
        r=sources({'source':'D(1,0,0,10,1,9,5,0,4);D(2,1,2,3,2,3,4,1,4)'})
        self.assertEqual([x[0] for x in r],[1,2]);self.assertEqual(r[0][1][1],[10,1])
    def test_types(self):
        validate({'gst':0,'paid':False,'line_items':[{'quantity':2}]})
        with self.assertRaises(ValueError): validate({'gst':False})
        self.assertEqual(cast('$1,000.00','number'),1000)
        self.assertEqual(cast('19/08/2026','date'),'2026-08-19')
    def test_predictions_excluded(self):
        self.assertEqual(convert([{'predictions':[{'result':[]}]}]),[])
    def test_absence_roundtrip(self):
        t={'id':1,'annotations':[{'id':2,'result':[{'from_name':'typed_fields','value':{'text':['{"payment_due_date":null}']}},
            {'from_name':'confirmed_absent','value':{'choices':['payment_due_date']}}]}]}
        self.assertEqual(convert([t])[0]['confirmed_absent'],['payment_due_date'])
        t['annotations'][0]['result'][0]['value']['text']=['{"payment_due_date":"2026-09-10"}']
        with self.assertRaises(ValueError):convert([t])

    def test_three_way_requires_review_on_disagreement(self):
        result = combine({"fields": {"total_cost": {"value": 10.0}}},
                         {"fields": {"total_cost": {"value": 11.0}}}, None)
        self.assertEqual(result["fields"]["total_cost"]["status"], "needs_review")
        self.assertFalse(result["ground_truth"])

if __name__=='__main__': unittest.main()
