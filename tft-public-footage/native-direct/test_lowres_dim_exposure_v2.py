"""Generated-only dim recovery safety and lazy second-pass tests."""
import unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
import numpy as np
import lowres_dim_exposure_v2 as v2
import lowres_dim_exposure_candidate as v1
F=v2.F
class DimRouteTest(unittest.TestCase):
    def test_no_gray_coin_claim(self):
        im=Image.new('RGB',(640,360),(25,25,25));d=ImageDraw.Draw(im);d.rectangle((300,295,306,301),fill=(100,100,100));d.rectangle((310,295,317,302),fill=(120,120,120));self.assertFalse(v1.original_coin_support(im,[300,295,307,302],[310,295,318,303]))
    def test_dim_edge_incomplete_veto_dark_only(self):
        im=Image.new('RGB',(640,360),(20,20,20));stage={'value':'3-1','roi':[242,0,254,7]};self.assertTrue(v2.source_edge_incomplete(im,stage,100));self.assertFalse(v2.source_edge_incomplete(im,stage,180));self.assertFalse(v2.source_edge_incomplete(im,{'value':'3-1','roi':[242,3,254,10]},100))
    def test_lazy_second_model_skipped_if_first_no_candidate(self):
        im=Image.new('RGB',(640,360),(65,65,65));
        def result():return {'status':'research_candidate_only','fields':{f:{'value':None,'roi':None,'attempts':[]} for f in F},'panel_eligible':False,'panel_geometry_source_origin_xy':[100,300]}
        with patch.object(v2.base,'predict',side_effect=[result(),result()]) as m:
            z=v2.predict(im);self.assertEqual(m.call_count,2);self.assertEqual(z['dim_exposure_audit']['normalization_model_calls'],1);self.assertTrue(all(w['value'] is None for w in z['fields'].values()))
    def test_exposure_does_not_trigger_bright_source(self):
        a,p,q=v1.exposure(Image.new('RGB',(640,360),(200,200,200)),F);self.assertEqual(q,{})
if __name__=='__main__':unittest.main()
