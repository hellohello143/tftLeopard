import unittest
from audit import count
class Contract(unittest.TestCase):
 def test_one_to_one(self):self.assertEqual(count([[0,0,8,8]],[[0,0,8,8],[0,0,8,8]]),1)
 def test_center_is_not_coverage(self):
    self.assertEqual(count([[4,4,6,6]],[[0,0,10,10]],True),1)
    self.assertEqual(count([[4,4,6,6]],[[0,0,10,10]]),0)
 def test_empty_and_distance(self):
    self.assertEqual(count([],[[0,0,8,8]]),0)
    self.assertEqual(count([[70,70,78,78]],[[0,0,8,8]],True),0)
