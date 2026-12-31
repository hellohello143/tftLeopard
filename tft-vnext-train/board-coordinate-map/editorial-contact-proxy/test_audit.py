import unittest
import numpy as np
from audit import point,associations,evaluate
class ContactProxyTest(unittest.TestCase):
 def test_half_open(self): self.assertEqual(point([0,0,8,10],True),[4,9])
 def test_one_to_one_and_threshold(self):
    self.assertEqual(associations([[0,0,8,8]],[[0,0,8,8],[0,0,8,8]]).__len__(),1)
    self.assertEqual(associations([[0,0,8,8]],[[99,99,107,107]]),{})
 def test_unmatched_enters_denominator(self):
    q=np.array([[[0,0],[40,0],[40,40],[0,40]]],float)
    out=evaluate([None],[[20,20]],q,[0],[])
    self.assertEqual(out['r8'],{'correct':0,'wrong_pad':0,'withheld':1})
    self.assertIsNone(out['median_euclidean_px'])
