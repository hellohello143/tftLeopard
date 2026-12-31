import unittest
import numpy as np
from PIL import Image
from experiment_gradient import spatial_gradient,descriptor,plan
class Tests(unittest.TestCase):
    def test_zero_gradient_and_dimensions(self):
        g=spatial_gradient(np.full((40,40,3),80,np.uint8))
        self.assertEqual(g.shape,(128,));self.assertTrue(np.isfinite(g).all());self.assertEqual(float(np.linalg.norm(g)),0)
    def test_orientation_and_finite_norm(self):
        a=np.full((40,40,3),20,np.uint8);a[8:32,16:27]=240
        x=spatial_gradient(a);y=spatial_gradient(a.transpose(1,0,2).copy())
        self.assertAlmostEqual(float(np.linalg.norm(x)),1,places=5);self.assertAlmostEqual(float(np.linalg.norm(y)),1,places=5)
        self.assertFalse(np.allclose(x,y))
    def test_exact_fixed_base_vector_fusion(self):
        r=np.random.default_rng(54);im=Image.fromarray(r.integers(0,256,(32,32,3),np.uint8))
        p=descriptor(im);g=descriptor(im,True)
        self.assertEqual(len(g),len(p)+128);np.testing.assert_allclose(g[:len(p)],.8*p,atol=1e-6)
        self.assertAlmostEqual(float(np.linalg.norm(g)),1,places=5)
    def test_distinct_old_locked_pose_not_used(self):
        p=plan();v=p["selected_views"]
        self.assertNotIn(["heldout","attack",205],[*v["gallery"],v["dev"],v["test"]])
        self.assertEqual(len({tuple(x)for x in [*v["gallery"],v["dev"],v["test"]]}),4)
if __name__=="__main__":unittest.main()
