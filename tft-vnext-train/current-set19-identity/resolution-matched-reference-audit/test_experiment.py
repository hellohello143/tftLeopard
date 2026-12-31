import unittest
import numpy as np
from experiment import Bank,accept,counts,calibrate,flips
class Test(unittest.TestCase):
 def test_runner_is_distinct_class(self):
  b=Bank([[1,0],[.99,.01],[0,1]],["a","a","b"])
  q=b.rank(np.array([1,0],np.float32));self.assertEqual(q[0],["a","b"]);self.assertEqual(q[2],1)
 def test_invalid_features_withheld(self):
  b=Bank([[1,0],[0,1]],["a","b"])
  for z in ([float("nan"),0],[0,0],[1,2,3]):
   self.assertIsNone(b.rank(np.array(z,np.float32)))
  with self.assertRaises(ValueError):Bank([[1,0],[0,0]],["a","b"])
 def test_known_denominator_hard_unknown_and_fallback(self):
  rows=[("a",(["a","b"],.95,.2)),("a",None),(None,(["b","a"],.97,.1))]
  p={"dev_score_grid":[.7,.9],"dev_gap_grid":[.01]}
  self.assertIsNone(calibrate(rows,p));c=counts(rows,None)
  self.assertEqual(c["known"],2);self.assertEqual(c["known_withheld"],2);self.assertEqual(c["unknown_withheld"],1)
  self.assertEqual(c["hard_unknown_false_accept_fraction"],0)
 def test_paired_flip(self):
  a=[(["a","b"],.96,.2),(["b","a"],.96,.2)];b=[(["b","a"],.96,.2),None]
  t=(.8,.1);q=flips(["a",None],a,b,t,t)
  self.assertEqual(q["correct_accepted->wrong_known_accepted"],1)
  self.assertEqual(q["unknown_false_accept->unknown_withheld"],1)
if __name__=="__main__":unittest.main()
