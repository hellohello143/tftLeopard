import unittest
from PIL import Image,ImageDraw
import numpy as np
from palette_rank_portable import PaletteBank,feature,square_rgb_portable
class Tests(unittest.TestCase):
 def fixture(self):
  im=Image.new('RGB',(90,60),'#404040');d=ImageDraw.Draw(im);d.rectangle((8,9,29,49),fill='orange');d.rectangle((55,9,76,49),fill='blue');boxes=[[5,7,33,52],[52,7,79,52]]
  x=np.stack([feature(square_rgb_portable(im.crop(b)),None)for b in boxes]);b=PaletteBank(['a','b'],x,{'a','b'});return im,boxes,b
 def test_strict_and_broad_single_pass(self):
  im,boxes,b=self.fixture();r=b.both(im,[('A','plausible_unit_body',boxes[0]),('B','avatar_like',boxes[1])],'a');self.assertEqual(r['strict']['ranked_body_hypotheses'][0]['observation_id'],'A');self.assertEqual(r['broad']['ranked_body_hypotheses'][0]['observation_id'],'A');self.assertFalse(r['broad']['association_verified']);self.assertIsNone(r['broad']['canonical_identity'])
 def test_class_order_max_and_missing(self):
  b=PaletteBank(['b','a','a'],[[1,0],[0,1],[.5,.5]],{'a','b'});self.assertEqual(b.classes,['a','b']);np.testing.assert_array_equal(b.scores([[1,0],[0,1]]),[[.5,1],[1,0]])
  with self.assertRaises(ValueError):PaletteBank(['b','a'],[[1,0],[0,1]],{'a','c'})
 def test_duplicate_ids_rejected(self):
  im,boxes,b=self.fixture()
  with self.assertRaises(ValueError):b.both(im,[('A','plausible_unit_body',boxes[0]),('A','avatar_like',boxes[1])],'a')
if __name__=='__main__':unittest.main()
