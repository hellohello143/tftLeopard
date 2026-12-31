import unittest
from audit import module,bytes_of
class Test(unittest.TestCase):
    def test_exact_payload(self):
        cm=module('center_test','supervised-center-head');torch,_=cm.backend()
        self.assertEqual(bytes_of({'a':torch.zeros(1,2,3),'b':[torch.ones(5,dtype=torch.int64)]}),64)
    def test_candidate_clipping(self):
        from audit import as_candidates
        cm=module('center_test2','supervised-center-head');torch,_=cm.backend()
        q=as_candidates({'boxes':torch.tensor([[-1.,-2.,12.,13.],[2.,2.,4.,4.]]),'scores':torch.tensor([.8,.9]),'labels':torch.tensor([1,0])},[10,10])
        self.assertEqual(len(q),1);self.assertEqual(q[0]['bbox'],[0,0,10,10])
if __name__=='__main__':unittest.main()
