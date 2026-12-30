from unittest import TestCase,main
from PIL import Image
import numpy as np
from verifier import features,rescore
class Tests(TestCase):
    def test_empty(self):self.assertEqual(rescore(Image.new('RGB',(640,360)),[],None,.7),[])
    def test_feature(self):
        a=np.zeros((60,65,3),np.uint8);v=features(a,32,12);self.assertEqual(v.shape,(24,));self.assertTrue(np.isfinite(v).all())
    def test_boundary(self):
        self.assertTrue(np.all(features(np.ones((60,65,3),np.uint8),0,0)==0))
    def test_abstention(self):
        class Toy:
            def predict_proba(self,x):return np.array([[.8,.2],[.2,.8]])
        cs=[{'source_ridge_point':[30,12]},{'source_ridge_point':[33,13]}];self.assertEqual(rescore(Image.new('RGB',(80,60)),cs,Toy(),.7),[cs[1]])
if __name__=='__main__':main()
