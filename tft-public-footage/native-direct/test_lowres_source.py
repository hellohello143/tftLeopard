"""Generated-only checks, no private data or OCR weights loaded."""
import unittest
from PIL import Image,ImageDraw
from lowres_source_predictor import *
class LowresSourceTest(unittest.TestCase):
    def test_other_rasters_rejected(self):
        for size in [(1280,720),(640,359),(480,360),(800,450)]:
            z=predict(Image.new('RGB',size));self.assertEqual(z['status'],'unsupported_viewport');self.assertTrue(all(v['value'] is None for v in z['fields'].values()));self.assertIsNone(z['game_state'])
    def test_source_bounds(self):
        self.assertEqual(original_box([0,1,1280,720]),[0,0,640,360]);self.assertEqual(original_box([3,5,11,13]),[1,2,6,7]);self.assertEqual(enlarged([0,0,640,360],1,1),[0,0,640,360])
    def test_conflicts_withheld(self):
        a=lambda v:{'readback':{'value':v},'roi':[1,1,3,4]}
        self.assertIsNone(resolve([a(1),a(7)]));self.assertIsNone(resolve([a(None)]));self.assertEqual(resolve([a(7),a(None),a(7)])['readback']['value'],7)
    def test_no_coin_without_warm_shape(self):
        im=Image.new('RGB',(640,360),(32,32,32));d=ImageDraw.Draw(im);d.rectangle((300,297,304,301),fill=(170,170,170));d.text((308,294),'19',fill=(215,215,215));self.assertEqual(coin_proposals(im,{'panel_origin_xy':[180,604]}),[])
    def test_flat_stage_withheld(self):self.assertFalse(source_stage_geometry(Image.new('RGB',(640,360)),[240,3,254,10]))
if __name__=='__main__':unittest.main()
