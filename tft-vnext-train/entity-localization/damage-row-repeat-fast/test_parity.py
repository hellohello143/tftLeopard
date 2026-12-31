import unittest,sys
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from fast_repeat import locate as fast
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'damage-row-repeat'));from repeat_rows import locate as old
class Test(unittest.TestCase):
 def test_generated(self):
    im=Image.new('RGB',(1280,720),(8,16,22));d=ImageDraw.Draw(im)
    for y in range(218,370,32):
        d.rectangle((1169,y,1193,y+24),fill=(155,100,45),outline='white')
        for x in range(1198,1238,6):d.rectangle((x,y+2,x+2,y+10),fill='white')
    a=old(im,scene='damage_panel_visible',viewport=[0,0,1280,720]);self.assertTrue(a);self.assertEqual(a,fast(im,scene='damage_panel_visible',viewport=[0,0,1280,720]))
 def test_noise_and_offset(self):
    rng=np.random.default_rng(712);im=Image.fromarray(rng.integers(0,255,(760,1340,3),dtype=np.uint8));v=[30,20,1310,740];self.assertEqual(old(im,scene='damage_panel_visible',viewport=v),fast(im,scene='damage_panel_visible',viewport=v))
 def test_unknown(self):
    im=Image.new('RGB',(640,360),'black');self.assertEqual(fast(im),old(im))
if __name__=='__main__':unittest.main()
