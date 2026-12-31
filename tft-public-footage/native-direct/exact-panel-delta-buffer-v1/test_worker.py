import unittest
import numpy as np
from PIL import Image
from worker import deltas,panel_pair
class Test(unittest.TestCase):
    def test_all_adjacent_8bit_pairs(self):
        # All 65,536 adjacent byte pairs present across both axes in RGB channels.
        x,y=np.indices((256,256));v=np.empty((256,512),np.uint8);v[:,0::2]=x;v[:,1::2]=y
        a=np.stack([v,255-v,v],axis=-1).astype(np.float32)/255
        for z in [a,a.transpose(1,0,2),a[:,::-1],a[:1,:1]]:
            xd=np.abs(np.diff(z,axis=1,prepend=z[:,:1]))
            yd=np.abs(np.diff(z,axis=0,prepend=z[:1]))
            for got,want in zip(deltas(z),(np.maximum(np.maximum(xd[:,:,0],xd[:,:,1]),xd[:,:,2]),np.maximum(np.maximum(yd[:,:,0],yd[:,:,1]),yd[:,:,2]))):
                self.assertEqual(got.tobytes(),want.tobytes())
    def test_complete_panel_records(self):
        old,new=panel_pair();rng=np.random.default_rng(20261231)
        for w,h in [(640,360),(1280,720)]:
            imgs=[Image.new('RGB',(w,h),(0,0,0)),Image.new('RGB',(w,h),(127,127,127)),Image.fromarray(rng.integers(0,256,(h,w,3),dtype=np.uint8)),Image.new('L',(w,h),127)]
            for z in imgs:self.assertEqual(old(z),new(z))
    def test_unsupported(self):
        old,new=panel_pair()
        with self.assertRaises(ValueError):new(Image.new('RGB',(3,4)))
