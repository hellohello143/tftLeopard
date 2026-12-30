"""Generated-only exact segment/independent timeline context and fallback policy tests."""
import unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
import numpy as np
import native720_stage_track_fallback as model
import native720_stage_track_v1_frozen as orig
F=model.F
class StageTrackTest(unittest.TestCase):
    def test_same_segment_grouping(self):
        rng=np.random.default_rng(123)
        for i in range(40):
            x=rng.random(735)<float(rng.uniform(.1,.95));self.assertEqual(model.segments(x),orig.segments(x))
    def test_expanded_world_bar_missing_plate(self):
        im=Image.new('RGB',(1280,720),(74,85,90));d=ImageDraw.Draw(im);d.rectangle((620,43,915,48),fill=(6,11,15));d.rectangle((742,44,914,47),fill=(66,172,186));d.text((637,19),'7-2',fill=(220,224,210));self.assertFalse(model.rail_context(im,{'bbox':[620,43,916,49]},'expanded')['eligible'])
    def test_expanded_plate_and_trim(self):
        im=Image.new('RGB',(1280,720),(100,105,115));d=ImageDraw.Draw(im);d.rectangle((495,0,785,28),fill=(20,48,52));d.rectangle((495,25,785,27),fill=(95,76,44));d.rectangle((495,29,784,33),fill=(5,7,9));d.rectangle((640,30,783,32),fill=(72,181,190));self.assertTrue(model.rail_context(im,{'bbox':[495,29,785,34]},'expanded')['eligible'])
    def test_collapsed_requires_both_plates(self):
        im=Image.new('RGB',(1280,720),(95,95,95));d=ImageDraw.Draw(im);d.rectangle((476,0,514,15),fill=(20,48,52));d.rectangle((486,4,496,9),fill=(210,210,205));self.assertFalse(model.rail_context(im,{'bbox':[516,2,755,8]},'collapsed')['eligible']);d.rectangle((757,0,794,15),fill=(20,48,52));d.rectangle((770,4,776,9),fill=(210,210,205));self.assertTrue(model.rail_context(im,{'bbox':[516,2,755,8]},'collapsed')['eligible'])
    def test_existing_stage_never_overwritten(self):
        z={'status':'research_candidate_only','fields':{F:{'value':'3-5','attempts':[]}},'elapsed_ms':0.0}
        with patch.object(model.base,'predict',return_value=z),patch.object(model,'fallback',side_effect=AssertionError('unexpected fallback')):self.assertEqual(model.predict(Image.new('RGB',(1280,720)))['fields'][F]['value'],'3-5')
if __name__=='__main__':unittest.main()
