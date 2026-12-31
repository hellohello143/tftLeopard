import unittest
from PIL import Image
import numpy as np
from batch_reader import BatchReader,CompactPPReader
class Fake:
 def __init__(self):self.calls=[]
 def run(self,k,d):
    x=d['x'];self.calls.append(x.copy());n=x.shape[0]
    # deterministic per-item token based on first source pixel (no cross batch coupling)
    o=np.zeros((n,3,3),np.float32);o[:,1,0]=1
    for i,a in enumerate(x):
      q=1 if a[0,0,0]<0 else 2;o[i,0,q]=1;o[i,2,q]=1
    return [o]
class Q:
 def __init__(self):self.s=Fake();self.vocab=['','X','Y']
class Tests(unittest.TestCase):
 def setUp(self):self.q=Q();self.r=BatchReader(self.q,max_batch=2)
 def test_exact_preprocess_old_input(self):
    im=Image.new('RGB',(23,7),(209,108,31));p=CompactPPReader(self.q);a=p.read(im);x=self.q.s.calls[-1]
    self.assertTrue(np.array_equal(x[0],self.r.tensor(im)));self.assertEqual(a,self.r.read_many([im])[0])
 def test_width_order_and_limits(self):
    images=[Image.new('RGB',s,c) for s,c in [((18,8),(20,20,20)),((30,8),(240,240,240)),((18,8),(240,240,240)),((30,8),(20,20,20)),((18,8),(20,20,20))]]
    out=self.r.read_many(images);self.assertEqual([q[0] for q in out],['XX','YY','YY','XX','XX'])
    shapes=[x.shape for x in self.q.s.calls];self.assertTrue(all(1<=x[0]<=2 for x in shapes));self.assertEqual(len(set(s[-1] for s in shapes)),2)
    for x in self.q.s.calls:
      self.assertEqual(x.dtype,np.float32)
 def test_empty(self):self.assertEqual(self.r.read_many([]),[]);self.assertEqual(self.q.s.calls,[])
 def test_identical_first_last(self):
    a=Image.new('RGB',(20,9),(20,30,40));b=Image.new('RGB',a.size,(250,250,250));q=BatchReader(self.q,3)
    o=q.logits_many([a,b,a]);self.assertTrue(np.array_equal(o[0],o[-1]));self.assertEqual(self.q.s.calls[-1].shape[0],3)
 def test_bad_batch(self):
    for n in (0,9,True):
      with self.assertRaises(ValueError):BatchReader(self.q,n)
 def test_wrong_output_shape(self):
    q=Q();q.s.run=lambda a,b:[np.zeros((1,3,4),np.float32)]
    with self.assertRaises(ValueError):BatchReader(q).read_many([Image.new('RGB',(20,8))])
if __name__=='__main__':unittest.main()
