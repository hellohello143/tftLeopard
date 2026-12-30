import unittest
import numpy as np
from PIL import Image,ImageDraw
from auto_shop_geometry import locate,BOUND,native_xyxy
from fast_shop_geometry import locate_fast,percentile_uint8
class TestEquivalent(unittest.TestCase):
 def test_quantiles(self):
  rng=np.random.default_rng(2)
  for n in (1,2,12,1000,25173):
   a=rng.integers(0,256,n,dtype=np.uint8)
   for p in (5,95):self.assertAlmostEqual(percentile_uint8(a,p),np.percentile(a,p),places=10)
 def test_source_native_geometry_equivalence(self):
  rng=np.random.default_rng(43)
  for w,h in ((1280,720),(640,360)):
   for j in range(24):
    im=Image.fromarray(rng.integers(0,256,(h,w,3),dtype=np.uint8))
    if j%2:
     dr=ImageDraw.Draw(im)
     dx=int(rng.choice([-4,-2,0,2,4]));dy=int(rng.choice([-4,-2,0,2,4]))
     for x in BOUND:
      dr.rectangle(native_xyxy((x-2+dx,628+dy,x+2+dx,687+dy),w,h),fill=tuple(int(v) for v in rng.integers(0,48,3)))
    a=locate(im);b=locate_fast(im)
    self.assertEqual(a.keys(),b.keys())
    for k in a:
     if k!='slots':self.assertEqual(a[k],b[k])
    self.assertEqual(len(a['slots']),len(b['slots']))
    for s,t in zip(a['slots'],b['slots']):
     self.assertAlmostEqual(s['dynamic_range'],t['dynamic_range'],places=10)
     self.assertEqual({k:v for k,v in s.items() if k!='dynamic_range'},{k:v for k,v in t.items() if k!='dynamic_range'})
if __name__=='__main__':unittest.main()
