import copy,tempfile,unittest
from pathlib import Path
from PIL import Image
from retained_diagnostic_integration import HUD,hud_atlas,historical_selected_atlas,sha
from shop_source_evidence import roi
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'generated.png';self.im=Image.new('RGB',(640,360),(20,30,40));self.im.save(self.p);self.h=sha(self.p.read_bytes());self.s={'sha256':self.h,'group_key':'fixture','native_size':[640,360],'timing':None}
 def tearDown(self):self.tmp.cleanup()
 def record(self):
  return {'source_sha256':self.h,'source_raster_rgb_sha256':sha(self.im.tobytes()),'native_size':[640,360],'group_key':'fixture','timestamp':None,'accepted_game_state':None,'predictor_policy':'native640','predictor_sha256':HUD['native640'][1],'fields':{'phase.round_raw':{'candidate_value':'3-1','source_roi':roi(self.im,[0,0,12,8]),'candidate_reason':'generated contract','accepted_value':None},'lobby.level':{'candidate_value':None,'source_roi':None,'candidate_reason':'unknown','accepted_value':None},'economy.gold':{'candidate_value':None,'source_roi':None,'candidate_reason':'unknown','accepted_value':None}}}
 def test_machine_hud_candidate_manual_hidden_separate(self):
  a=hud_atlas(self.im,self.s,self.record(),('lobby.level','economy.gold'),'a'*64);self.assertEqual(len(a['claims']),5);self.assertEqual(sum(q['status']=='not_visible'for q in a['claims']),2);self.assertEqual(sum(q['origin']=='machine_prediction'and q['status']=='known'for q in a['claims']),0);self.assertEqual(len(a['candidates']),1)
 def test_bad_roi_or_accepted_value_rejected(self):
  r=self.record();r['fields']['phase.round_raw']['source_roi']['roi_sha256']='0'*64
  with self.assertRaises(ValueError):hud_atlas(self.im,self.s,r)
  r=self.record();r['fields']['phase.round_raw']['accepted_value']='3-1'
  with self.assertRaises(ValueError):hud_atlas(self.im,self.s,r)
 def test_manual_hidden_provenance_required(self):
  with self.assertRaises(ValueError):hud_atlas(self.im,self.s,self.record(),('lobby.level',),None)
 def test_historic_local_selection_no_canonical(self):
  q={'source_sha256':self.h,'verified':True,'reviewers':['fixture-a','fixture-b']};r={'source_sha256':self.h,'native_size':[640,360],'capture_patch':None,'timestamp':None,'owner':None,'panel':q|{'printed_name':'Example','outer_bbox':[550,50,640,250]},'body':q|{'bbox':[200,100,240,160]},'selection':q|{'direct_visible_selection':True,'evidence_kind':'unambiguous_visible_selection','competing_target_unresolved':False,'selection_bbox':[199,145,242,165]}};a,g=historical_selected_atlas(self.p,self.s,r,'a'*64);self.assertEqual(len(g['graph']['reviewed_associations']),1);self.assertEqual(g['historical_review_sha256'],'a'*64);self.assertIsNone(g['graph']['canonical_identity']);self.assertTrue(all(c['field']!='unit.identity'or c['status']=='unknown'for c in a['claims']))
if __name__=='__main__':unittest.main()
