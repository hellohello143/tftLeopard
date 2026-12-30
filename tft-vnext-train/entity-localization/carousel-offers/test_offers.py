import unittest
from PIL import Image, ImageDraw
from offer_badges import locate
class Test(unittest.TestCase):
    def test_gate(self):
        for scene in ["unknown","combat","planning"]: self.assertEqual([],locate(Image.new("RGB",(1280,720)),scene=scene))
    def test_blank(self):
        self.assertEqual([],locate(Image.new("RGB",(1280,720),(180,173,127)),scene="carousel_observed"))
    def test_marker(self):
        im=Image.new("RGB",(1280,720),(174,160,95)); d=ImageDraw.Draw(im)
        d.rectangle([489,241,510,260],fill=(5,6,6));d.ellipse([494,248,505,254],fill=(45,53,48));d.rectangle([489,268,510,290],fill=(11,15,22)); d.line([490,288,507,270],fill="yellow",width=4)
        a=locate(im,scene="carousel_observed");self.assertTrue(any(abs(v["point_xy_px"][0]-500)<4 and abs(v["point_xy_px"][1]-250)<4 for v in a))
        self.assertTrue(all(all(c[k] is None for k in ["unit_id","item_id","holder","board_cell"]) for c in a))
    def test_unsupported_aspect(self): self.assertEqual([],locate(Image.new("RGB",(480,640)),scene="carousel_observed"))
if __name__=="__main__":unittest.main()
