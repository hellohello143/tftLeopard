"""Generated-only exact native geometry and policy tests."""
import unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
import native720_exact_speed as exact
import stage_crosscheck_predictor as old
from geometry import candidate_boxes
from roi_panel_guarded_predictor import panel_candidates_roi
class NativeExactTest(unittest.TestCase):
    def test_same_stage_evidence_policy(self):
        for v in ['3-5',None]:
            for aa in [[],[None],['3-5'],['4-5'],['3-5','4-5']]:self.assertEqual(exact.evidence_policy(v,aa),old.evidence_policy(v,aa))
    def test_same_native_geometry_on_generated(self):
        a=Image.new('RGB',(1280,720),(30,32,35));d=ImageDraw.Draw(a);d.text((490,5),'3-5',fill=(230,230,230));d.rectangle((170,590,1130,719),fill=(12,12,12));self.assertEqual(exact.panel_candidates_roi_fast(a),panel_candidates_roi(a));h=[[480,3,505,19],[511,6,535,19]];self.assertEqual(exact.candidate_boxes_fast(a,'phase.round_raw',h),candidate_boxes(a,'phase.round_raw',h))
    def test_unsupported_shape_before_ocr(self):
        with patch.object(exact,'load',return_value=({},{})):
            r=exact.predict(Image.new('RGB',(640,360)));self.assertEqual(r['status'],'unsupported_viewport');self.assertIsNone(r['game_state'])
if __name__=='__main__':unittest.main()
