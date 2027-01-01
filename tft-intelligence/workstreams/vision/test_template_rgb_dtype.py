import unittest
import numpy as np
from PIL import Image
import vision

def reference(c,t):
    a=np.asarray(c.resize((32,32),Image.Resampling.BILINEAR),dtype=float)
    b=np.asarray(t.resize((32,32),Image.Resampling.BILINEAR),dtype=float)
    return 1.-float(np.mean(np.abs(a-b)))/255.

class TemplateDtypeTests(unittest.TestCase):
    def test_exact_scores_rgb_and_floating_modes(self):
        r=np.random.default_rng(39)
        images=[Image.fromarray(r.integers(0,256,(h,w,3),dtype=np.uint8)) for h,w in [(14,12),(32,32),(59,71),(66,29)] for _ in range(8)]
        images.extend([Image.new("RGB",(32,32),color) for color in ["black","white","red","blue"]])
        for c in images:
            for t in images:
                self.assertEqual(vision.template_score(c,t),reference(c,t))
        f=[Image.fromarray(r.normal(0,100,(16,17)).astype(np.float32)) for _ in range(4)]
        for c in f:
            for t in f:
                self.assertEqual(vision.template_score(c,t),reference(c,t))
    def test_memory(self):
        a=vision._template32(Image.new("RGB",(32,32)))
        self.assertEqual((a.dtype,a.nbytes),(np.dtype(np.int16),6144))
