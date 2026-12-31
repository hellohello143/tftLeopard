import unittest
import numpy as np
from audit import interpolate_edges, safe_slots
class Contract(unittest.TestCase):
 def test_endpoints_and_midpoint(self):
    a=np.array([[0,0],[8,0],[8,8],[0,8]],float); b=a+np.array([40,0])
    actual=interpolate_edges(a,b,3)
    self.assertTrue(np.array_equal(actual[0],a) and np.array_equal(actual[-1],b))
    self.assertTrue(np.array_equal(actual[1],(a+b)/2))
 def test_boundary_disk_unknown(self):
    q=np.array([[0,0],[10,0],[10,10],[0,10]],float)
    self.assertEqual(safe_slots((5,5),[q],4),0);self.assertIsNone(safe_slots((5,5),[q],5))
 def test_ambiguous_and_outside_unknown(self):
    q=np.array([[0,0],[10,0],[10,10],[0,10]],float)
    self.assertIsNone(safe_slots((5,5),[q,q],1)); self.assertIsNone(safe_slots((11,4),[q],0))
 def test_bad_radius(self):
    with self.assertRaises(ValueError):safe_slots((5,5),[],-1)
