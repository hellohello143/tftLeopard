import unittest
import numpy as np
from PIL import Image
from item_shapes_channels import directional_max,item_shapes_channels
from item_shapes_stride import item_shapes_stride
class ExactChannels(unittest.TestCase):
 def test_raw_dtype_border_ties_strides(self):
    rng=np.random.default_rng(17);a=rng.integers(0,256,(63,91,3),dtype=np.uint8).astype(np.float32)
    for rgb in (a,a[::-1,::2],np.zeros((15,18,3),np.float32),a[:1],a[:,:1],np.array([[[255,255,0],[0,0,255]]],np.float32)):
      for axis in (0,1):
        old=np.max(np.abs(np.diff(rgb,axis=axis,prepend=np.take(rgb,[0],axis=axis))),axis=2)
        alt=directional_max(rgb,axis)
        self.assertEqual(old.dtype,alt.dtype);self.assertEqual(old.tobytes(),alt.tobytes())
 def test_invalid_dtype(self):
    with self.assertRaises(ValueError):directional_max(np.zeros((4,5,3),np.uint8),0)
    with self.assertRaises(ValueError):directional_max(np.zeros((4,5,3),np.float32),2)
 def test_payload_flat_noise(self):
    a=np.random.default_rng(37).integers(0,256,(360,640,3),dtype=np.uint8)
    for im in (Image.fromarray(a),Image.new('RGB',(640,360)),Image.new('RGB',(90,90))):
      for c in (0,1,16,64,128):
        self.assertEqual(item_shapes_channels(im,c),item_shapes_stride(im,c))
