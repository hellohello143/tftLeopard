from PIL import Image
import unittest
import numpy as np
from worker import read_rgb,panel_pair
class Contract(unittest.TestCase):
    def test_plain_rgb_only(self):
        im=Image.new('RGB',(20,20));self.assertIs(read_rgb(im),im)
        z=Image.new('L',(20,20));self.assertEqual(read_rgb(z).tobytes(),z.convert('RGB').tobytes())
        class Sub(Image.Image):pass
        s=Sub();s.im=im.im;s._mode=im.mode;s._size=im.size
        self.assertIsNot(read_rgb(s),s)
    def test_panel_bytes_and_records(self):
        a,b=panel_pair()
        rng=np.random.default_rng(34)
        for size in [(640,360),(1280,720)]:
            for im in [Image.new('RGB',size,(20,45,80)),Image.fromarray(rng.integers(0,256,(size[1],size[0],3),dtype=np.uint8)),Image.new('L',size)]:
                prior=im.tobytes();self.assertEqual(a(im),b(im));self.assertEqual(im.tobytes(),prior)
