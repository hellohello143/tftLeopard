"""Generated-only unit and contract tests. No source images or private weights required."""
import copy,tempfile,unittest,sys
from pathlib import Path
from contracts import *
from unified_inference import frame_candidates,make_demo,auth
class FakeReader:
 meta={'reader':'fake-generated-only'}
 def __init__(self,value=None,score=.9):self.calls=[];self.value=value;self.score=score
 def __call__(self,crop,field):
  self.calls.append(field)
  return dict(value=self.value if self.value is not None else ('3-2' if field==FIELDS[0] else 4),score=self.score,reason='fake_candidate')
class FakeEntity:
 meta={'reader':'fake-generated-only'}
 def __call__(self,img):return [dict(marker_xyxy=[10,20,30,24],estimated_body_xyxy=[10,24,30,50],marker_score=.8,entity_kind='unknown',occupancy='unknown',zone='unknown',evidence_status='unreviewed_candidate')]
class Cases(unittest.TestCase):
 def setUp(self):self.img,self.profile,self.digest=make_demo()
 def run_model(self,profile=None,model=None,entity=None,**kwargs):
  return frame_candidates(self.img,profile or self.profile,self.digest,model or FakeReader(),entity,source_class=kwargs.get('source_class','generated_fixture'),profile_sha='e'*64,grant=kwargs.get('grant'))
 def test_known_hidden_gated(self):
  model=FakeReader();p=self.run_model(model=model,entity=FakeEntity())
  self.assertEqual(len(model.calls),2);self.assertNotIn(FIELDS[1],model.calls)
  self.assertTrue(p['no_gameplay_facts_promoted']);self.assertFalse(p['ocr'][0]['confirmed_gameplay']);self.assertIsNone(p['ocr'][1]['value']);self.assertIsNone(p['ocr'][0]['probability'])
  self.assertTrue(p['entities']['candidate_only'])
 def test_crop_hash_tamper_preflight(self):
  x=copy.deepcopy(self.profile);x['fields'][2]['roi_rgb_sha256']='a'*64;m=FakeReader()
  with self.assertRaises(ValueError):self.run_model(x,m)
  self.assertFalse(m.calls)
 def test_truth_and_future_keys(self):
  for k,v in [('manual_ground_truth',3),('available_future_ms',10),('neighbor_frame',0)]:
   x=copy.deepcopy(self.profile);x['fields'][0][k]=v
   with self.assertRaises(ValueError):self.run_model(x)
 def test_modern_panel_and_crop_refusal(self):
  # Unknown top panel/choice/crop must not be forced into legacy bottom-HUD geometry.
  for layout in ('modern_top_shop','modern_choice_overlay','cropped_item_area','unknown'):
   x=copy.deepcopy(self.profile);x['layout']=layout
   with self.assertRaises(ValueError):self.run_model(x)
  with self.assertRaises(ValueError):
   frame_candidates(self.img.resize((640,360)),self.profile,self.digest,FakeReader(),None,source_class='generated_fixture',profile_sha='e'*64)
 def test_duplicate_and_oob(self):
  x=copy.deepcopy(self.profile);x['fields'][1]['field']=x['fields'][0]['field']
  with self.assertRaises(ValueError):self.run_model(x)
  x=copy.deepcopy(self.profile);x['fields'][0]['roi_xyxy']=[0,0,641,1]
  with self.assertRaises(ValueError):self.run_model(x)
 def test_type_and_scores(self):
  for value in [True,'bad',100000]:
   with self.assertRaises(ValueError):self.run_model(model=FakeReader(value))
  with self.assertRaises(ValueError):self.run_model(model=FakeReader(score=float('nan')))
 def test_source_binding(self):
  x=copy.deepcopy(self.profile);x['source_sha256']='a'*64
  with self.assertRaises(ValueError):self.run_model(x)
 def test_local_missing_grant(self):
  with self.assertRaises(ValueError):self.run_model(source_class='authorized_completed_local')
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):auth(Path(d),Path(d)/'not.sqlite','fake','a'*64)
 def test_traversal_and_output_overwrite(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):contained(d,'../outside')
   p=Path(d)/'r.json';write(p,{'value':1})
   with self.assertRaises(ValueError):write(p,{'value':2})
   self.assertEqual(read(p),{'value':1})
 def test_continuous_entity_body_validation(self):
  self.assertTrue(continuous_box_valid([103.0,129.0,129.0,173.0],(640,640)))
  self.assertFalse(continuous_box_valid([0,0,float('nan'),10],(640,640)))
  self.assertFalse(continuous_box_valid([0,0,641.1,10],(640,640)))
 def test_raw_model_text_not_in_output(self):
  class Text(FakeReader):
   def __call__(self,crop,field):return dict(value=None,score=.9,reason='arbitrary text not exported',attempts=['private arbitrary glyph text'])
  p=self.run_model(model=Text());s=json.dumps(p);self.assertNotIn('arbitrary text',s);self.assertNotIn('private arbitrary',s)
if __name__=='__main__':unittest.main(verbosity=2)
