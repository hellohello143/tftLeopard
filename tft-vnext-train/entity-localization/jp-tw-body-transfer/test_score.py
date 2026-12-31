import unittest
from score import matches,iou
class Test(unittest.TestCase):
 def test_iou(self):self.assertEqual(iou([0,0,10,10],[0,0,10,10]),1)
 def test_only_max_cardinality(self):self.assertEqual(len(matches([[0,0,10,10],[0,0,10,10]],[[0,0,10,10]])),1)
