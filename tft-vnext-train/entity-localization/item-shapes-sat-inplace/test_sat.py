import unittest
import numpy as np
from PIL import Image
from item_shapes_sat import sat_inplace,item_shapes_sat
from item_shapes_channels import item_shapes_channels
from proposals import _sat
class ExactSAT(unittest.TestCase):
 def test_integral_float_order(self):
    rng=np.random.default_rng(13)
    for a in (rng.integers(0,256,(396,704),dtype=np.uint8).astype(np.float32),rng.normal(size=(160,704)).astype(np.float32),np.full((875,704),-0.,np.float32)):
      x=_sat(a);y=sat_inplace(a);self.assertEqual(x.dtype,y.dtype);self.assertEqual(x.tobytes(),y.tobytes())
 def test_fallback_layout(self):
    a=np.zeros((396,704),np.float64)
    for x in (a,a.astype(np.float32)[:,::-1],np.zeros((12,14),np.float32)):
      self.assertEqual(sat_inplace(x).tobytes(),_sat(x).tobytes())
 def test_payload(self):
    rng=np.random.default_rng(31)
    for im in (Image.new('RGB',(640,360)),Image.fromarray(rng.integers(0,256,(720,1280,3),dtype=np.uint8)),Image.new('RGB',(90,90))):
      for cap in (0,1,16,64,128):self.assertEqual(item_shapes_sat(im,cap),item_shapes_channels(im,cap))
