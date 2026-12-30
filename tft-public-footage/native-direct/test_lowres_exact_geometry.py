"""Pure generated geometry parity; no private source files or weights."""
import unittest
import numpy as np
from PIL import Image,ImageDraw
from lowres_exact_geometry import panel_candidates_roi_fast,candidate_boxes_fast
from roi_panel_guarded_predictor import panel_candidates_roi
from geometry import candidate_boxes
import lowres_source_v32_exact as fast
class ExactGeometryTest(unittest.TestCase):
    def test_panel_exact_at_both_source_dimensions(self):
        rng=np.random.default_rng(72);im=Image.fromarray(rng.integers(0,256,(360,640,3),dtype=np.uint8));up=im.resize((1280,720),Image.Resampling.BILINEAR)
        for x in [Image.new('RGB',(640,360)),im,up]:self.assertEqual(panel_candidates_roi(x),panel_candidates_roi_fast(x))
    def test_geometry_exact_for_source_derived_text_bands(self):
        im=Image.new('RGB',(640,360),(25,28,31));d=ImageDraw.Draw(im);d.text((237,3),'3-5',fill=(231,230,229));d.text((100,295),'Lvl10',fill=(231,231,231));d.text((305,295),'1096',fill=(230,228,227));norm=im.resize((1280,720),Image.Resampling.BILINEAR)
        for f,hints,s in [('phase.round_raw',[[474,6,502,21],[511,6,535,19]],None),('lobby.level',[[206,590,222,605],[192,590,212,605]],[180,580,250,624]),('economy.gold',[[610,591,650,606]],[590,580,680,625])]:self.assertEqual(candidate_boxes(norm,f,hints,s),candidate_boxes_fast(norm,f,hints,s))
    def test_reject_other_size_without_weights(self):
        for sz in [(1280,720),(640,359),(480,360)]:z=fast.predict(Image.new('RGB',sz));self.assertEqual(z['status'],'unsupported_viewport');self.assertIsNone(z['game_state'])
if __name__=='__main__':unittest.main()
