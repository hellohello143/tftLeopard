from unittest import TestCase,main
import numpy as np
from transfer import pairs
class Test(TestCase):
    def test_cardinality(self):
        q=np.array([[.95,.72],[.68,.3]]);self.assertEqual(set(pairs(q,q>=.5)),{(0,1),(1,0)})
    def test_no_hits(self):
        q=np.array([[.12,.14]]);self.assertEqual(pairs(q,q>=.5),[])
    def test_empty(self):
        q=np.zeros((0,2));self.assertEqual(pairs(q,q>=.5),[])
if __name__=='__main__':main()
