import io,hashlib,unittest
from unittest.mock import patch
from PIL import Image
from adapter import run,literal_number,valid_viewport
class Read:
 def __init__(self,a):self.a=iter(a)
 def read(self,im):return next(self.a)
class T(unittest.TestCase):
 def setUp(self):
  f=io.BytesIO();Image.new('RGB',(640,360),'#121212').save(f,'PNG');self.raw=f.getvalue();self.kw=dict(source_sha256=hashlib.sha256(self.raw).hexdigest(),locator='generated signal',group_key='fixture',private=False,scene='damage_panel_visible',viewport=[0,0,640,360])
  self.row=dict(row_index=0,row_bbox_xyxy=[580,100,638,116],portrait_bbox_candidate=[580,100,590,110],number_bbox_candidate=[592,100,625,108],numeric_damage=None)
 def test_no_guesses(self):
  with patch('adapter.locate',return_value=[self.row]):
    d,i=run(self.raw,**self.kw,reader=Read([('1,234',.99),('1,234',.98)]))
  self.assertEqual(i['unknown_rows'],1);self.assertIsNone(i['row_count_candidate'])
  self.assertEqual(d['candidates'][0]['value'],'1,234');c=d['claims'][0];self.assertEqual(c['status'],'unknown');self.assertIsNone(c['value']);self.assertEqual(c['field'],'hud.text_raw');self.assertEqual(len(d['claim_evidence']),3);self.assertFalse(d['catalog_entries'])
  self.assertFalse(d['source_policy'][0]['training_allowed']);self.assertFalse(d['source_policy'][0]['redistribute_allowed'])
 def test_unknown_scene(self):
  self.kw['scene']='unknown'
  with patch('adapter.locate') as m:
    d,i=run(self.raw,**self.kw);m.assert_not_called()
  self.assertFalse(d['claims']);self.assertIsNone(i['row_count_candidate'])
 def test_unverified_viewport_abstains(self):
  self.kw['viewport']=[0,0,639,360]
  with patch('adapter.locate') as m:
    d,i=run(self.raw,**self.kw);m.assert_not_called()
  self.assertFalse(d['claims'])
 def test_exact_hash_required(self):
  self.kw['source_sha256']='bad';self.assertRaises(ValueError,run,self.raw,**self.kw)
 def test_occlusion_withheld(self):
  with patch('adapter.locate',return_value=[self.row]):
    d,i=run(self.raw,**self.kw,occlusions=[[600,100,630,108]],reader=Read([]))
  self.assertEqual(i['unknown_rows'],1);self.assertFalse(d['candidates'])
 def test_literal_conflict(self):
  self.assertIsNone(literal_number(Image.new('RGB',(80,20)),Read([('1234',.99),('1,234',.99)])))
 def test_generated_validation(self):
  with patch('adapter.locate',return_value=[self.row]):
    d,i=run(self.raw,**self.kw)
  r=next(e for e in d['evidence'] if e['bbox_xyxy_px']==self.row['number_bbox_candidate'])
  self.assertEqual(r['hash_basis'],'raw_rgb')
  self.assertEqual(r['roi_sha256'],hashlib.sha256(Image.new('RGB',(640,360),'#121212').crop(self.row['number_bbox_candidate']).tobytes()).hexdigest())
if __name__=='__main__':unittest.main()
