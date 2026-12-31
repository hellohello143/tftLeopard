import unittest
import numpy as np
from PIL import Image
from item_shapes_stride import grid,rect_grid,item_shapes_stride
from item_shapes import _rect,item_shapes
from proposals import _sat
class Parity(unittest.TestCase):
 def test_raw_regular_rects(self):
    s=_sat(np.random.default_rng(102).normal(size=(375,704)).astype(np.float32))
    y,x=np.mgrid[round(.10*375):round(.80*375):2,round(.08*704):round(.92*704):2];g=grid(704,375)
    for a,t,b,r in [(-8,-6,8,6),(-2,-9,1,9),(-5,-5,9,7)]:
      self.assertEqual(rect_grid(s,g,a,t,b,r).tobytes(),_rect(s,x+a,y+t,x+b,y+r).tobytes())
 def test_flat_ties_and_noise(self):
    for rgb in [np.zeros((360,640,3),np.uint8),np.random.default_rng(7).integers(0,256,(525,1000,3),dtype=np.uint8)]:
      im=Image.fromarray(rgb)
      for c in (0,1,8,64,128):self.assertEqual(item_shapes_stride(im,c),item_shapes(im,c))
 def test_aspect_and_invalid(self):
    for im in [Image.new('RGB',(480,360)),Image.new('RGB',(85,100)),Image.new('RGB',(1800,160))]:
      self.assertEqual(item_shapes_stride(im,16),item_shapes(im,16))
    with self.assertRaises(ValueError):item_shapes_stride(Image.new('RGB',(640,360)),129)
