"""Generated controls for geometry support proposals. No game pixels."""
import unittest
import numpy as np
from support import features,candidates,select,MAX_CANDIDATES,FEATURE_VERSION

def overlap(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-x*y
    return x*y/u if u else 0

class SupportTest(unittest.TestCase):
    def test_features_finite_edge_and_flat(self):
        rgb=np.full((36,58,3),35,dtype=np.uint8)
        for b in ([0,0,18,18],[40,18,58,36],[12,5,30,23]):
            f=features(rgb,b,[0,0,58,36],18,0.2,0)
            self.assertEqual(f.shape,(68,))
            self.assertTrue(np.isfinite(f).all())
    def test_empty_candidate_union(self):
        rgb=np.zeros((36,58,3),dtype=np.uint8)
        a,x=candidates(rgb,[0,0,58,36],18,lambda *args:[],lambda *args,**kw:[])
        self.assertEqual(a,[]);self.assertEqual(x.shape,(0,68))
    def test_selection_scope_nms(self):
        def item(b):return ({"hint_xyxy":b,"geometry_verified":True,"owner_relation_evidenced":True,"owner_candidate_ids":["bad"],"slot_kind":"equipped"},0)
        entries=[item([0,0,10,10]),item([1,0,11,10]),item([20,0,30,10]),item([40,0,50,10])]
        pred=select(entries,np.array([.75,.85,.54,.55]),.55,overlap)
        self.assertEqual([q["hint_xyxy"] for q in pred],[[1,0,11,10],[40,0,50,10]])
        for q in pred:
            self.assertFalse(q["geometry_verified"])
            self.assertFalse(q["owner_relation_evidenced"])
            self.assertEqual(q["owner_candidate_ids"],[])
            self.assertEqual(q["slot_kind"],"unknown")
        self.assertEqual(select(entries,np.zeros(4),.55,overlap),[])
if __name__=="__main__":unittest.main()

