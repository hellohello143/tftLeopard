import unittest
from PIL import Image,ImageDraw
from panel_star_pip_candidate import *
class TestPip(unittest.TestCase):
 def fixture(self,kind='two'):
  im=Image.new('RGB',(1280,720),(28,35,40))
  if kind=='two':
   for x in (1190,1205):
    a=Image.fromarray(np.uint8(star_template(9)*255));im.paste((230,240,250),(x-6,124),a)
  elif kind=='line':ImageDraw.Draw(im).line((1175,131,1224,131),fill='white',width=2)
  elif kind=='far':ImageDraw.Draw(im).polygon([(50,60),(55,67),(62,63),(58,72),(63,81),(55,77),(48,82),(51,72),(43,65)],fill='white')
  return im
 def panel(self):return {'source_sha256':'0'*64,'reviewed_visible_detail_panel':True,'panel_outer_xyxy':[1114,119,1279,550]}
 def test_two_candidate_only(self):
  r=candidate_pips(self.fixture(),'0'*64,self.panel());self.assertEqual(r['candidate_visible_pip_count'],2);self.assertFalse(r['verified_count']);self.assertIsNone(r['unit_star_tier'])
 def test_no_panel_or_blank(self):
  self.assertIsNone(candidate_pips(self.fixture(),'0'*64,{})['candidate_visible_pip_count'])
  for v in ('blank','line','far'):self.assertIsNone(candidate_pips(self.fixture(v),'0'*64,self.panel())['candidate_visible_pip_count'],v)
 def test_wrong_source_bbox(self):
  self.assertIsNone(candidate_pips(self.fixture(),'1'*64,self.panel())['candidate_visible_pip_count'])
  p=self.panel()|{'panel_outer_xyxy':[10,10,20,20]};self.assertIsNone(candidate_pips(self.fixture(),'0'*64,p)['candidate_visible_pip_count'])
if __name__=='__main__':unittest.main()
