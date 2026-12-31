import unittest
from score import match,iou
class Test(unittest.TestCase):
 def test_same_box_iou(self):self.assertEqual(iou([1,2,10,15],[1,2,10,15]),1)
 def test_duplicate_not_multiple_matches(self):self.assertEqual(len(match([[1,2,10,15],[1,2,10,15]],[[1,2,10,15]])),1)
