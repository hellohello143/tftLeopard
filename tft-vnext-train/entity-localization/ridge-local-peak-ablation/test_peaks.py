import unittest
import numpy as np
from PIL import Image,ImageDraw
from audit import locate
from peak_ablation import select,locate_alt
class Test(unittest.TestCase):
    def test_frozen_parity(self):
        rng=np.random.default_rng(777);im=Image.fromarray(rng.integers(0,256,(360,640,3),dtype=np.uint8))
        d=ImageDraw.Draw(im);d.rectangle((220,100,240,101),fill=(0,255,0))
        for c in (8,16,40):self.assertEqual(select(im,c,alternative=False),locate(im,c))
    def test_smaller_peak_superset(self):
        rng=np.random.default_rng(919);im=Image.fromarray(rng.integers(0,256,(360,640,3),dtype=np.uint8))
        a=select(im,40,alternative=False,trace=True);b=select(im,40,alternative=True,trace=True)
        self.assertGreaterEqual(b['raw_peak_count'],a['raw_peak_count'])
        self.assertEqual(b['uncapped_retained'][:16],locate_alt(im,16));self.assertEqual(locate_alt(im,40)[:8],locate_alt(im,8))
    def test_invalid_and_blank(self):
        im=Image.new('RGB',(640,360));self.assertEqual(locate_alt(im,0),[]);self.assertEqual(locate_alt(im,8),[])
if __name__=='__main__':unittest.main()
