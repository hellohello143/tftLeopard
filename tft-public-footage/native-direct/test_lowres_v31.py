"""Generated-only tests of V3.1 economy fallback restrictions."""
import unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
import lowres_source_v31 as v31
import lowres_source_v3 as v3

def sample(value,vals):return {'value':value,'views':[{'value':v} for v in vals],'pp_inferences':len(vals)}
class LowresV31Test(unittest.TestCase):
    def setUp(self):self.im=Image.new('RGB',(640,360),(25,25,25));self.box=[120,295,126,302];self.pan={'panel_origin_xy':[180,604]}
    def test_conflicting_reliable_digit_views_no_rescue(self):
        with patch.object(v31.v2,'local_views',return_value=sample(None,[1,7])) as m:
            v,_,_=v31.rescue_digit(self.im,self.box);self.assertIsNone(v);self.assertEqual(m.call_count,1)
    def test_missing_view_can_be_rescued_only_consistently(self):
        for alt,expected in [(sample(7,[7,7]),7),(sample(1,[1,1]),None)]:
            with patch.object(v31.v2,'local_views',side_effect=[sample(None,[7,None]),alt]):
                self.assertEqual(v31.rescue_digit(self.im,self.box)[0],expected)
    def test_mismatched_lexical_level_withheld(self):
        with patch.object(v31.v3,'level_rows',return_value=[(self.box,[100,295,126,302])]),patch.object(v31,'rescue_digit',return_value=(7,self.box,[{'value':7},{'value':7}])),patch.object(v31,'label_read',return_value={'raw_value':1,'score':.98}):
            self.assertIsNone(v31.level_fallback(self.im,self.pan)[0]['readback']['value'])
    def test_weak_contradictory_lexical_value_not_overwritten(self):
        with patch.object(v31.v3,'level_rows',return_value=[(self.box,[100,295,126,302])]),patch.object(v31,'rescue_digit',return_value=(7,self.box,[{'value':7},{'value':7}])),patch.object(v31,'label_read',side_effect=[{'raw_value':1,'score':.7},{'raw_value':7,'score':.99}]):
            self.assertIsNone(v31.level_fallback(self.im,self.pan)[0]['readback']['value'])
    def test_coin_source_support_requires_chroma(self):
        d=ImageDraw.Draw(self.im);d.rectangle((300,297,304,301),fill=(173,173,173));d.rectangle((307,297,310,301),fill=(215,215,215));q={'coin_roi':[600,594,610,604],'roi':[614,594,622,604]};self.assertFalse(v3.source_coin_support(self.im,q))
    def test_unsupported_routes_do_not_load_weights(self):
        z=v31.predict(Image.new('RGB',(1280,720)));self.assertEqual(z['status'],'unsupported_viewport');self.assertIsNone(z['game_state'])
if __name__=='__main__':unittest.main()
