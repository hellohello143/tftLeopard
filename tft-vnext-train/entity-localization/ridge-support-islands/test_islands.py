import unittest
import numpy as np
from PIL import Image
from islands import representatives,separate,locate_alt
class Tests(unittest.TestCase):
    def test_plateau_one_stable(self):
        s=np.zeros((20,30));s[3:7,4:12]=20;roi=np.ones_like(s,bool)
        self.assertEqual(representatives(s,roi),[(7,4,20.)])
    def test_separated_secondary(self):
        s=np.zeros((20,30));s[5:7,4:7]=30;s[5:7,13:16]=25;roi=np.ones_like(s,bool)
        q=representatives(s,roi)
        self.assertEqual(len(q),2);self.assertEqual(len(separate(q)),2) # old dx<14,dy<7 suppresses second disconnected island
    def test_connected_support_no_extras(self):
        s=np.zeros((20,30));s[5,4:16]=13;s[5,4]=30;s[5,15]=25
        self.assertEqual(len(representatives(s,np.ones_like(s,bool))),1)
    def test_proximity_gate(self):
        self.assertEqual(separate([(0,0,20.),(7,0,19.),(8,0,18.)]),[(0,0,20.),(8,0,18.)])
    def test_blank_and_prefix(self):
        a=Image.new('RGB',(640,360));self.assertEqual(locate_alt(a),[])
        im=Image.fromarray(np.random.default_rng(89).integers(0,256,(360,640,3),dtype=np.uint8))
        self.assertEqual(locate_alt(im,40)[:8],locate_alt(im,8))
if __name__=='__main__':unittest.main()
