import unittest
from unittest.mock import patch, Mock
from PIL import Image
import locale_route as r
class Reader:
 def __init__(self,vs):self.vs=iter(vs)
 def read(self,img):return next(self.vs)
class Tests(unittest.TestCase):
 def setUp(self):
    self.im=Image.new('RGB',(640,360));self.e=dict(schema=r.SCHEMA,locale=r.JA,rgb_sha256=r.rgb_digest(self.im))
 def test_exact_binding(self):
    self.assertTrue(r.eligible(self.im,self.e));q=self.im.copy();q.putpixel((0,0),(1,0,0));self.assertFalse(r.eligible(q,self.e))
 def test_bad_schema_missing_locale(self):
    self.assertFalse(r.eligible(self.im,dict(self.e,schema='untrusted')));self.assertFalse(r.eligible(self.im,None));self.assertFalse(r.eligible(self.im,dict(self.e,locale='ja-JP')))
 def test_unknown_original_record_exact(self):
    old={'fields':{}}
    with patch.object(r.original,'predict',return_value=old) as f:
      o,a=r.predict(self.im,None,None);self.assertIs(o,old);self.assertEqual(a['v5_lexical_reads'],0);f.assert_called_once_with(self.im)
 def test_conflicting_fourth_script(self):
    rr=Reader([('レベル 5',.98),('レベル 5',.99),('等級 5',.01)])
    self.assertIsNone(r.lexical(self.im,(100,100,124,108),rr)[0])
 def test_scope(self):
    rr=Reader([('Lvl 5',.98)]*3);self.assertIsNone(r.lexical(self.im,(100,100,124,108),rr)[0])
    rr=Reader([('レベル 5',.98)]*3);self.assertEqual(r.lexical(self.im,(100,100,124,108),rr)[0],('レベル',5))
 def test_prior_conflict(self):
    self.assertEqual(r.choose({5},None),5);self.assertEqual(r.choose({5},5),5);self.assertIsNone(r.choose({5},6));self.assertIsNone(r.choose({5,6},None))
 def test_digit_gate(self):
    for value,expected in [(None,None),(6,None),(5,5)]:
      base=dict(status='research_candidate_only',panel_eligible=True,panel_geometry_source_origin_xy=(100,300),fields={r.F:dict(value=None,roi=None,reason='test',attempts=[])})
      rr=Reader([('レベル 5',.98)]*3)
      with patch.object(r.original.base,'predict',return_value=base),patch.object(r.original.v3,'level_rows',return_value=[([120,290,123,296],[104,290,124,296])]),patch.object(r.original.loc,'source_rows',return_value=[]),patch.object(r.original.v31,'rescue_digit',return_value=(value,[120,290,123,296],[])):
        z,a=r.predict(self.im,self.e,rr);self.assertEqual(z['fields'][r.F]['value'],expected);self.assertEqual(a['digit_attempts'],1)
 def test_hidden_skip_medium(self):
    base=dict(status='research_candidate_only',panel_eligible=False,fields={})
    with patch.object(r.original.base,'predict',return_value=base):
      z,a=r.predict(self.im,self.e,None);self.assertIs(z,base);self.assertEqual(a['v5_lexical_reads'],0)
if __name__=='__main__':unittest.main()
