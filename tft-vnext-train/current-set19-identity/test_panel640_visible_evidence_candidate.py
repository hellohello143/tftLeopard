import unittest
from PIL import Image,ImageDraw
import numpy as np
from types import SimpleNamespace
from panel640_visible_evidence_candidate import panel640_candidates
from panel_star_pip_candidate import star_template
H='0'*64
class Engine:
 def __init__(self):
  self.matcher=SimpleNamespace(predict=lambda im,th:{'canonical_id':'q'})
  self.ocr=SimpleNamespace(read=lambda im:'Qiyana');self.th={}
 def candidate(self,*args):return {'literal_text_candidate':'Qiyana','portrait_art_candidate':'q','corroborated_reference_candidate':'q','canonical_identity':None,'status':'corroborated_review_candidate'}
class TestPanel640(unittest.TestCase):
 def fixture(self,kind='three'):
  im=Image.new('RGB',(640,360),(20,30,40))
  if kind=='three':
   for x in (590,599,608):
    a=Image.fromarray(np.uint8(star_template(5)*255));im.paste((230,240,250),(x-4,61),a)
  elif kind=='notification':
   for x in (160,170,180):
    a=Image.fromarray(np.uint8(star_template(5)*255));im.paste((230,240,250),(x,61),a)
  return im
 def panel(self):return {'source_sha256':H,'reviewed_visible_detail_panel':True,'panel_outer_xyxy':[557,60,640,275],'header_visibility':'complete_visible','literal_name_visibility':'complete_visible','portrait_visibility':'complete_visible'}
 def run_(self,panel=None,kind='three',**kw):return panel640_candidates(self.fixture(kind),H,panel if panel is not None else self.panel(),'en_US',Engine(),**kw)
 def test_generated_three_pip_candidate(self):
  r=self.run_();self.assertEqual(r['panel_pip_candidate']['candidate_visible_pip_count'],3);self.assertIsNone(r['unit_star_tier']);self.assertIsNone(r['canonical_identity'])
 def test_no_panel_and_notification(self):
  r=self.run_({},'notification');self.assertIsNone(r['panel_pip_candidate']['candidate_visible_pip_count'])
 def test_partial_header_name_and_art(self):
  p=self.panel()|{'header_visibility':'partial_or_hidden','literal_name_visibility':'partial_or_hidden'}
  r=self.run_(p);self.assertIsNone(r['panel_pip_candidate']['candidate_visible_pip_count']);self.assertIsNone(r['panel_literal']['literal_text_candidate']);self.assertEqual(r['panel_literal']['portrait_art_candidate'],'q');self.assertIsNone(r['panel_literal']['corroborated_reference_candidate'])
  p=self.panel()|{'portrait_visibility':'partial_or_hidden'}
  r=self.run_(p);self.assertEqual(r['panel_literal']['literal_text_candidate'],'Qiyana');self.assertIsNone(r['panel_literal']['portrait_art_candidate']);self.assertIsNone(r['panel_literal']['corroborated_reference_candidate'])
 def test_partial_visible_three_item_icons_not_equipment_fact(self):
  p=self.panel()|{'equipment_display':{'source_sha256':H,'visible_count_independently_reviewed':True,'reviewed_visible_icon_count':3,'icon_bboxes':[[560,180,580,200],[582,180,602,200],[604,180,620,200]],'visibility':'partial_visible_square_group','geometry_reviewed_or_proposed':True}}
  r=self.run_(p);self.assertEqual(r['equipment_display']['reviewed_visible_icon_count'],3);self.assertFalse(r['equipment_display']['complete_visible_group']);self.assertIsNone(r['equipment_display']['inventory_state']);self.assertIsNone(r['item_group_rank']['spatial_candidate_id'])
 def test_unknown_competitor_prevents_group_link(self):
  p=self.panel()|{'equipment_display':{'source_sha256':H,'visible_count_independently_reviewed':True,'reviewed_visible_icon_count':3,'icon_bboxes':[[560,180,580,200],[582,180,602,200],[604,180,620,200]],'visibility':'complete_visible_square_group','geometry_reviewed_or_proposed':True}}
  gs=[{'body_observation_id':'unknown','source_sha256':H,'visibility':'partial_or_hidden','geometry_reviewed_or_proposed':True,'icon_bboxes':[]}]
  r=self.run_(p,competitors=gs,competitor_set_complete_reviewed=True);self.assertIsNone(r['item_group_rank']['spatial_candidate_id']);self.assertFalse(r['body_association_verified'])
 def test_count_without_geometry_rejects(self):
  p=self.panel()|{'equipment_display':{'source_sha256':H,'visible_count_independently_reviewed':True,'reviewed_visible_icon_count':3,'icon_bboxes':[]}}
  with self.assertRaises(ValueError):self.run_(p)
if __name__=='__main__':unittest.main()
