import unittest
import numpy as np
from profiles import PROFILES,expected_count
from audit import best_ious
class Test(unittest.TestCase):
    def test_expected_counts(self):
        shapes=[(20,36),(20,36),(10,18)]
        self.assertEqual(expected_count(shapes,PROFILES['original']),(24300,15))
        self.assertEqual(expected_count(shapes,PROFILES['shifted_octave']),(24300,15))
        self.assertEqual(expected_count(shapes,PROFILES['dense_half_octave']),(43740,27))
        self.assertEqual(expected_count(shapes,PROFILES['compact_level_half_octave']),(14580,9))
        self.assertEqual(expected_count(shapes,PROFILES['ratio_dense']),(40500,25))
    def test_shared_head_incompatible(self):
        with self.assertRaises(ValueError):expected_count([(1,1),(1,1)],(((4,),(4,8)),((1.,),(1.,))))
    def test_exact_iou(self):
        self.assertAlmostEqual(best_ious([[0,0,10,10]],np.array([[0,0,20,20],[50,50,100,100]]),(2.,2.))[0],1.)
        self.assertAlmostEqual(best_ious([[0,0,10,10]],np.array([[0,0,20,20]]),(1.,1.))[0],.25)
if __name__=='__main__':unittest.main()
