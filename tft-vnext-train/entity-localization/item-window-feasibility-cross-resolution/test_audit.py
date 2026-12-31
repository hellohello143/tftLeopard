import unittest
import numpy as np
from audit import geometries,assess
class GeometryTests(unittest.TestCase):
 def test_cardinality_not_independent_existence(self):
  x=assess(np.array([[0,0,10,10]]),[[0,0,10,10],[0,0,10,10]])
  self.assertEqual(x['iou_exists'],2);self.assertEqual(x['iou_matches'],1)
  self.assertEqual(x['center_exists'],2);self.assertEqual(x['center_matches'],1)
 def test_empty_and_boundaries(self):
  self.assertEqual(assess(np.zeros((0,4),dtype=int),[[0,0,10,10]])['center_matches'],0)
  self.assertEqual(assess(np.array([[0,0,10,10]]),[])['refs'],0)
 def test_grid_full_contains_roi(self):
  a=geometries(1280,720,False);b=geometries(1280,720,True)
  self.assertTrue(set(map(tuple,a)).issubset(set(map(tuple,b))))
