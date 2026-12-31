import tempfile,unittest
from pathlib import Path
from PIL import Image
from shop_evidence_cascade import sha
from panel1280_source_contract import run_source
from test_panel1280_visible_evidence_candidate import Engine
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'synthetic.png';self.im=Image.new('RGB',(1280,720),(30,40,50));self.im.save(self.p);self.h=sha(self.p.read_bytes())
 def tearDown(self):self.tmp.cleanup()
 def fixture(self):
  slots=[]
  for i in range(3):
   b=[1130+i*48,357,1174+i*48,402];slots.append({'source_sha256':self.h,'slot':i,'visibility':'visible_occupied_icon' if i==0 else 'visible_empty_slot','bbox_xyxy_px':b,'crop_rgb_sha256':sha(self.im.crop(b).tobytes()),'independently_reviewed':True})
  e={'source_sha256':self.h,'slot_observations':slots,'reviewed_expected_visible_slot_indices':[0,1,2],'slot_layout_reviewers':['review-a','review-b'],'slot_layout_complete_reviewed':True,'visible_count_independently_reviewed':True,'reviewed_visible_icon_count':1,'icon_bboxes':[slots[0]['bbox_xyxy_px']],'visibility':'complete_visible_square_group','geometry_reviewed_or_proposed':True}
  return {'source_sha256':self.h,'reviewed_visible_detail_panel':True,'panel_outer_xyxy':[1114,119,1280,550],'header_visibility':'unknown','literal_name_visibility':'unknown','portrait_visibility':'unknown','equipment_display':e}
 def run_(self,p):return run_source(self.p,self.h,p,'en_US',Engine())
 def test_complete_attested_slots_not_body_truth(self):
  r=self.run_(self.fixture());self.assertTrue(r['equipment_display']['complete_visible_group']);self.assertIsNone(r['equipment_display']['inventory_state']);self.assertIsNone(r['item_group_rank']['spatial_candidate_id'])
 def test_missing_slot_and_attestation_fail_closed(self):
  p=self.fixture();p['equipment_display']['slot_observations'].pop();r=self.run_(p);self.assertFalse(r['equipment_display']['complete_visible_group']);self.assertEqual(r['equipment_display']['reviewed_visible_icon_count'],1)
  p=self.fixture();p['equipment_display']['slot_layout_reviewers']=['same','same'];self.assertFalse(self.run_(p)['equipment_display']['complete_visible_group'])
 def test_crop_wrong_count_and_overlap_reject(self):
  p=self.fixture();p['equipment_display']['slot_observations'][1]['crop_rgb_sha256']='0'*64
  with self.assertRaises(ValueError):self.run_(p)
  p=self.fixture();p['equipment_display']['icon_bboxes']=[p['equipment_display']['slot_observations'][1]['bbox_xyxy_px']]
  with self.assertRaises(ValueError):self.run_(p)
  p=self.fixture();p['equipment_display']['slot_observations'][1]['bbox_xyxy_px']=p['equipment_display']['slot_observations'][0]['bbox_xyxy_px']
  with self.assertRaises(ValueError):self.run_(p)
 def test_source_hash_mismatch(self):
  with self.assertRaises(ValueError):run_source(self.p,'0'*64,self.fixture(),'en_US',Engine())
if __name__=='__main__':unittest.main()
