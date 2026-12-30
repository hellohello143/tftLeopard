import unittest
from PIL import Image
import numpy as np
from rail import candidate_features,body_from_rail,detect
from train_rail import scene
class PredictAll:
    def predict_proba(self,x):return np.repeat([[.1,.9]],len(x),axis=0)
class RailTests(unittest.TestCase):
    def test_small_input(self):
        f,bb,_=candidate_features(Image.new('RGB',(1000,30)));self.assertEqual(f.shape,(0,37));self.assertEqual(bb,[])
    def test_synthetic_candidates(self):
        im,gt=scene(27405);f,bb,grid=candidate_features(im)
        self.assertEqual(grid,(512,288));self.assertEqual(f.shape,(len(bb),37));self.assertGreater(len(bb),0);self.assertLessEqual(len(bb),96);self.assertGreater(len(gt),0);self.assertTrue(np.isfinite(f).all())
    def test_source_coordinates(self):
        b=body_from_rail([100,50,120,55],(1024,576),(512,288))
        self.assertTrue(0<=b[0]<b[2]<=1024 and 0<=b[1]<b[3]<=576);self.assertGreater(b[1],100)
    def test_unknown_claims(self):
        im,_=scene(178);r=detect(im,{'model':PredictAll(),'threshold':.1},cap=3)
        self.assertLessEqual(len(r),3)
        for c in r:self.assertIsNone(c['identity']);self.assertEqual(c['occupancy'],'unknown')
if __name__=='__main__':unittest.main()
