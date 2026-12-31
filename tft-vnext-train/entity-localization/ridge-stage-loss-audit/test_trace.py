import unittest
import numpy as np
from PIL import Image,ImageDraw
from audit import assess,locate
from trace_ridges import trace,project,project_array
class Test(unittest.TestCase):
    def test_exact_projection(self):
        points=np.array([(47,8),(475,240),(300,100),(10,70)])
        for w,h in [(640,360),(480,270),(800,450)]:self.assertEqual(project_array(points,w,h).tolist(),[project(int(x),int(y),w,h) for x,y in points])
    def test_generated_parity(self):
        for w,h in [(640,360),(480,270),(800,450)]:
            rng=np.random.default_rng(42);im=Image.fromarray(rng.integers(0,256,(h,w,3),dtype=np.uint8));d=ImageDraw.Draw(im);d.rectangle((w//3,h//3,w//3+20,h//3+1),fill=(0,255,0))
            q,s=trace(im)
            for c in (8,16,40):self.assertEqual(q[:c],locate(im,c))
    def test_empty_and_assess(self):
        im=Image.new('RGB',(640,360));q,s=trace(im);self.assertEqual(q,[]);self.assertEqual(len(s['threshold_gt12']),0)
        m,exists=assess([[0,0,10,10]],[[0,0,10,10],[0,0,10,10]])
        self.assertEqual(m,1);self.assertEqual(exists.tolist(),[True,True])
if __name__=='__main__':unittest.main()
