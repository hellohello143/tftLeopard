import unittest
from PIL import Image,ImageDraw
import numpy as np
from choices import locate as c1
from choices_v2 import locate as c2
from hover import locate as hover
from evidence import locate
from stars import locate as stars,_template
class Tests(unittest.TestCase):
    def test_blank(self):
        im=Image.new('RGB',(1280,720),'white')
        self.assertFalse(c1(im));self.assertFalse(c2(im));self.assertFalse(hover(im))
        self.assertFalse(locate(im)['state_write'])
    def test_unknown_star(self):self.assertEqual(stars(Image.new('RGB',(30,20),'yellow')),[])
    def test_synthetic_star(self):
        im=np.zeros((29,45,3),np.uint8);im[4:25,3:24][_template()]=[245,214,80]
        r=stars(Image.fromarray(im),verified_rank_region=True)
        self.assertEqual(len(r),1);self.assertIsNone(r[0]['canonical_rank'])
    def test_three_cards(self):
        im=Image.new('RGB',(640,360),(57,77,48));d=ImageDraw.Draw(im)
        for l in (115,259,403):
            d.rectangle((l,93,l+116,271),fill=(93,78,190));d.rectangle((l+19,110,l+97,254),fill=(10,9,22));d.rectangle((l+40,128,l+72,152),fill=(253,197,85))
        r=c2(im);self.assertEqual(len(r),3);self.assertTrue(all(q['canonical_augment_id'] is None and q['selection_state']=='unknown' for q in r))
if __name__=='__main__':unittest.main()
