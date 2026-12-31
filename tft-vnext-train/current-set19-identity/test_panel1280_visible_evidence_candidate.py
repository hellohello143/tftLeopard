import unittest
from types import SimpleNamespace
from PIL import Image
from panel1280_visible_evidence_candidate import panel1280_candidates
H='a'*64
class Engine:
 def __init__(self):
  self.matcher=SimpleNamespace(predict=lambda im,th:{'canonical_id':'example'})
  self.ocr=SimpleNamespace(read=lambda im:'Example');self.th={}
 def candidate(self,*args):return {'literal_text_candidate':'Example','portrait_art_candidate':'example','corroborated_reference_candidate':'example','canonical_identity':None,'status':'corroborated_review_candidate'}
class TestPanel1280(unittest.TestCase):
 def setUp(self):self.im=Image.new('RGB',(1280,720),(20,30,40))
 def panel(self):return {'source_sha256':H,'reviewed_visible_detail_panel':True,'panel_outer_xyxy':[1114,119,1280,550],'header_visibility':'unknown','literal_name_visibility':'complete_visible','portrait_visibility':'partial_or_hidden'}
 def fixture(self,states):
  slots=[];icons=[]
  for i,v in enumerate(states):
   b=[1130+i*48,357,1174+i*48,402];slots.append({'source_sha256':H,'slot':i,'visibility':v,'bbox_xyxy_px':b,'independently_reviewed':True})
   if v=='visible_occupied_icon':icons.append(b)
  incomplete=any(v in ('partial_or_occluded','unknown')for v in states)
  return {'source_sha256':H,'slot_observations':slots,'reviewed_visible_icon_count':len(icons) if not incomplete else None,'visible_count_independently_reviewed':not incomplete,'icon_bboxes':icons,'visibility':'complete_visible_square_group'if not incomplete else 'partial_or_occluded','geometry_reviewed_or_proposed':True,'explicit_zero_visible_squares_reviewed':not icons and not incomplete}
 def run_(self,panel,**kw):return panel1280_candidates(self.im,H,panel,'en_US',Engine(),**kw)
 def test_clipped_portrait_literal_only(self):
  r=self.run_(self.panel());self.assertEqual(r['panel_literal']['literal_text_candidate'],'Example');self.assertIsNone(r['panel_literal']['portrait_art_candidate']);self.assertIsNone(r['panel_literal']['corroborated_reference_candidate']);self.assertIsNone(r['canonical_identity']);self.assertIsNone(r['owner'])
 def test_unreviewed_and_clipped_profile(self):
  r=self.run_({});self.assertEqual(r['status'],'unreviewed_visible_panel')
  r=self.run_(self.panel()|{'panel_outer_xyxy':[1110,120,1273,479]});self.assertEqual(r['panel_literal']['status'],'unsupported_panel_profile');self.assertIsNone(r['panel_literal']['literal_text_candidate'])
 def test_complete_three_slots_no_body_claim(self):
  e=self.fixture(['visible_occupied_icon','visible_empty_slot','visible_occupied_icon']);r=self.run_(self.panel()|{'equipment_display':e});self.assertEqual(r['equipment_display']['reviewed_visible_icon_count'],2);self.assertTrue(r['equipment_display']['complete_visible_group']);self.assertIsNone(r['equipment_display']['inventory_state']);self.assertIsNone(r['item_group_rank']['spatial_candidate_id'])
 def test_partial_occupied_blocks_complete(self):
  e=self.fixture(['partial_or_occluded','visible_empty_slot','visible_empty_slot']);r=self.run_(self.panel()|{'equipment_display':e});self.assertFalse(r['equipment_display']['complete_visible_group']);self.assertIsNone(r['equipment_display']['reviewed_visible_icon_count']);self.assertEqual([s['visibility']for s in r['equipment_display']['reviewed_slot_observations']],['partial_or_occluded','visible_empty_slot','visible_empty_slot'])
 def test_explicit_empty_display_not_inventory(self):
  e=self.fixture(['visible_empty_slot']*3);r=self.run_(self.panel()|{'equipment_display':e});self.assertEqual(r['equipment_display']['reviewed_visible_icon_count'],0);self.assertTrue(r['equipment_display']['complete_visible_group']);self.assertIsNone(r['equipment_display']['item_identities']);self.assertIsNone(r['equipment_display']['inventory_state'])
 def test_wrong_source_and_duplicate_slot(self):
  e=self.fixture(['visible_occupied_icon','visible_empty_slot','visible_empty_slot']);e['slot_observations'][0]['source_sha256']='b'*64
  with self.assertRaises(ValueError):self.run_(self.panel()|{'equipment_display':e})
  e=self.fixture(['visible_occupied_icon','visible_empty_slot','visible_empty_slot']);e['slot_observations'][1]['slot']=0
  with self.assertRaises(ValueError):self.run_(self.panel()|{'equipment_display':e})
if __name__=='__main__':unittest.main()
