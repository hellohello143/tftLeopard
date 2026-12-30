import unittest
from PIL import Image,ImageDraw
from detail_panel_profile_candidate import propose_detail_panel
H='0'*64
class Tests(unittest.TestCase):
 def test_constructed_bars_propose_not_reviewed(self):
  im=Image.new('RGB',(1280,720),(20,30,40));d=ImageDraw.Draw(im)
  d.rectangle((1121,251,1240,266),fill=(25,180,50));d.rectangle((1121,267,1210,281),fill=(40,130,220))
  r=propose_detail_panel(im,H);self.assertEqual(r['status'],'unconfirmed_standard_detail_profile');self.assertFalse(r['reviewed_visible_detail_panel'])
 def test_absent_or_wrong_regions(self):
  im=Image.new('RGB',(1280,720),'black');self.assertIsNone(propose_detail_panel(im,H)['panel_candidate'])
  d=ImageDraw.Draw(im);d.rectangle((20,251,220,266),fill=(25,180,50));d.rectangle((20,267,200,281),fill=(40,130,220));self.assertIsNone(propose_detail_panel(im,H)['panel_candidate'])
 def test_unsupported_viewport(self):
  self.assertIsNone(propose_detail_panel(Image.new('RGB',(1280,720)),H,[0,0,1200,700])['panel_candidate'])
  self.assertIsNone(propose_detail_panel(Image.new('RGB',(800,600)),H)['panel_candidate'])
if __name__=='__main__':unittest.main()
