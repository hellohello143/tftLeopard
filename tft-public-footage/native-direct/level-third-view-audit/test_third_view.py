import unittest
from PIL import Image
import third_view as m

class ThirdView(unittest.TestCase):
 def setUp(self):
    self.im=Image.new('RGB',(80,40)); v=dict(prefix='lvl',value=5,score=.92)
    self.q=dict(source=m.REASON,label_roi=[2,2,12,6],readback=dict(value=5,whole_label_views=[v,v]))
    self.r={'fields':{m.FIELD:{'value':5,'roi':[9,2,12,6],'reason':m.REASON,'attempts':[self.q]}}}
 def run_case(self,out):
    return m.verify(self.im,self.r,lambda im:(out,.01),lambda x:x)
 def test_conflict(self):
    o,s=self.run_case(('lvl',6));self.assertIsNone(o['fields'][m.FIELD]['value']);self.assertEqual(5,self.r['fields'][m.FIELD]['value']);self.assertEqual(s['third_conflicts'],1)
 def test_locale(self):
    self.assertIsNone(self.run_case(('nivel',5))[0]['fields'][m.FIELD]['value'])
 def test_unparsed(self):
    o,s=self.run_case(None);self.assertIs(o,self.r);self.assertEqual(s['third_unparsed'],1)
 def test_agreement_and_dedup(self):
    self.r['fields'][m.FIELD]['attempts'].append(self.q);o,s=self.run_case(('lvl',5));self.assertIs(o,self.r);self.assertEqual(s['new_reads'],1)
 def test_withheld(self):
    self.r['fields'][m.FIELD]['value']=None;self.assertEqual(self.run_case(('lvl',5))[1]['new_reads'],0)
 def test_complete(self):
    self.q['readback']['whole_label_views'].append(self.q['readback']['whole_label_views'][0]);self.assertEqual(self.run_case(('lvl',5))[1]['new_reads'],0)
 def test_wrong_evidence(self):
    self.q['readback']['whole_label_views'][1]={'prefix':'lvl','value':6,'score':.9}
    with self.assertRaises(ValueError):self.run_case(None)
if __name__=='__main__':unittest.main()
