"""Generated score-split and call-cap controls."""
import unittest
import numpy as np
from score_frame import predict_frame,predict_groupwise

class Toy:
    def __init__(self):self.calls=[]
    def predict_proba(self,x):
        self.calls.append(len(x));p=np.asarray(x[:,0],dtype=np.float64)
        return np.column_stack([1-p,p])

def fake(image,roi,size,edge,prior):
    # Equal boxes in separate groups are deliberate: must not cross-NMS.
    p=np.asarray(roi,dtype=np.float32)
    entries=[({"hint_xyxy":[0,0,10,10],"slot_kind":"unknown"},0) for _ in p]
    return entries,np.repeat(p[:,None],68,axis=1)

def choose(entries,p,threshold,iou):
    # Each group independently chooses at most one candidate for this box.
    if not len(entries):return []
    index=int(np.argmax(p))
    return [dict(entries[index][0],score=float(p[index]))] if p[index]>=threshold else []

class Frame(unittest.TestCase):
    def check(self,groups,cap,expected_calls):
        x=Toy();y=Toy()
        args=(None,groups,fake,None,None,choose,None,.55)
        old,n=predict_groupwise(x,*args);new,m=predict_frame(y,*args,row_cap=cap)
        self.assertEqual(len(old),len(new))
        self.assertEqual(m,len(expected_calls));self.assertEqual(y.calls,expected_calls)
        self.assertEqual(n,len(x.calls))
        for a,b in zip(old,new):
            self.assertEqual(a[0],b[0]);self.assertEqual(a[1].tobytes(),b[1].tobytes())
            self.assertEqual(a[2].tobytes(),b[2].tobytes());self.assertEqual(a[3],b[3])
    def test_empty_and_group_scoped_nms(self):
        self.check([((),10),((.72,.8),10),((),10),((.55,),10),((.1,),10)],8,[4])
    def test_cap_flush_and_oversized_group_no_drop(self):
        self.check([((.7,.8),10),((.8,.1),10),((.1,.8,.2,.9),10),((),10),((.8,),10)],3,[2,2,3,1,1])
    def test_all_empty(self):
        self.check([((),10),((),10)],3,[])
    def test_bad_cap(self):
        with self.assertRaises(ValueError):predict_frame(Toy(),None,[],fake,None,None,choose,None,row_cap=0)
if __name__=="__main__":unittest.main()

