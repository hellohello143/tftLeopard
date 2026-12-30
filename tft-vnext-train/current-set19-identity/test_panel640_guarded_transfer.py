import unittest
from types import SimpleNamespace
from PIL import Image
from panel640_guarded_transfer import guarded_panel640
H='0'*64
class Engine:
 def __init__(self):
  self.matcher=SimpleNamespace(predict=lambda im,th:{'canonical_id':'review-candidate'});self.th={}
 def candidate(self,*args):raise AssertionError('literal route forbidden')
 @property
 def ocr(self):raise AssertionError('640 literal OCR forbidden')
class Tests(unittest.TestCase):
 def panel(self):return {'source_sha256':H,'reviewed_visible_detail_panel':True,'panel_outer_xyxy':[557,60,640,275],'literal_name_visibility':'complete_visible','portrait_visibility':'complete_visible','header_visibility':'unknown'}
 def test_explicit_literal_guard(self):
  r=guarded_panel640(Image.new('RGB',(640,360)),H,self.panel(),'en_US',Engine())
  self.assertIsNone(r['panel_literal']['literal_text_candidate']);self.assertEqual(r['panel_literal']['literal_status'],'not_attempted_640_resolution_guard')
  self.assertEqual(r['panel_literal']['portrait_art_candidate'],'review-candidate');self.assertIsNone(r['panel_literal']['corroborated_reference_candidate'])
 def test_clipped_portrait_unknown(self):
  p=self.panel()|{'portrait_visibility':'partial_or_hidden'}
  r=guarded_panel640(Image.new('RGB',(640,360)),H,p,'en_US',Engine());self.assertIsNone(r['panel_literal']['portrait_art_candidate']);self.assertIsNone(r['canonical_identity'])
 def test_no_panel_unknown(self):
  r=guarded_panel640(Image.new('RGB',(640,360)),H,{},'en_US',Engine());self.assertIsNone(r['panel_literal']['literal_text_candidate']);self.assertIsNone(r['panel_pip_candidate']['candidate_visible_pip_count'])
if __name__=='__main__':unittest.main()
