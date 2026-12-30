import unittest
import numpy as np
from selection_ring_candidate import rank_contact
from vector_ring_candidate import rank_contact_vector
class TestVectorRing(unittest.TestCase):
 def test_equal_generated_masks(self):
  rng=np.random.default_rng(73)
  for i in range(72):
   mask=(rng.random((120,160))>.65).astype(np.float32)
   x=float(rng.uniform(15,135));y=float(rng.uniform(15,105));w=float(rng.uniform(10,34))
   bb=[max(0,x-w/2),max(0,y-35),min(160,x+w/2),y]
   a=rank_contact(mask,bb,[x,y]);b=rank_contact_vector(mask,bb,[x,y])
   self.assertEqual(a,b)
if __name__=='__main__':unittest.main()
