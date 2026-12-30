import unittest
from benchmark_modern import iou,matching
class MatchingTests(unittest.TestCase):
 def test_empty(self):
  self.assertEqual(matching([],[[0,0,1,1]]),([], [0.]))
 def test_one_to_one(self):
  b=[0,0,10,10];m,best=matching([b,b],[b]);self.assertEqual(len(m),1);self.assertEqual(best,[1.])
 def test_max_cardinality(self):
  # A overlaps both references, B can match only first: maximum-cardinality avoids greedy A→first losing B.
  gt=[[0,0,10,10],[4,0,14,10]]
  p=[[1,0,11,10],[0,0,10,10]]
  m,best=matching(p,gt);self.assertEqual(len(m),2);self.assertEqual({(x,y) for x,y,_ in m},{(0,1),(1,0)})
 def test_invalid_low_iou_excluded(self):
  m,best=matching([[0,0,2,2]],[[0,0,10,10]]);self.assertEqual(m,[]);self.assertEqual(best,[.04])
 def test_projection_iou_scale_invariant(self):
  a=[1,2,3,4];b=[1,2,4,5]
  self.assertEqual(iou(a,b),iou([2*x for x in a],[2*x for x in b]))
if __name__=='__main__':unittest.main()
