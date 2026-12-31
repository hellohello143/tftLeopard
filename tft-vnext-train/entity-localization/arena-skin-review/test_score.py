import unittest
from score import match,iou
class Test(unittest.TestCase):
 def test_cardinality(self):
  self.assertEqual(len(match([[0,0,10,10],[2,2,12,12]],[[1,1,11,11],[3,3,13,13]])),2)
 def test_incompatible(self):self.assertEqual(match([[0,0,5,5]],[[10,10,20,20]]),[])
