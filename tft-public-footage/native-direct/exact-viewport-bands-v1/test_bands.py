import unittest
from PIL import Image
import numpy as np
from viewport_bands import ExactBands,PIL_VERSION

@unittest.skipUnless(PIL_VERSION=="13.0.0","optimization enabled only on verified Pillow")
class TestBands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng=np.random.default_rng(4963)
        noise=rng.integers(0,256,(1440,2560,3),dtype=np.uint8)
        yy,xx=np.indices((1440,2560),sparse=True)
        stripes=np.empty((1440,2560,3),np.uint8)
        stripes[:,:,0]=(xx%2)*255;stripes[:,:,1]=(yy%2)*255;stripes[:,:,2]=((xx+yy)%3)*127
        edge=np.zeros_like(noise)
        for y in [0,1,252,254,255,256,257,1021,1022,1023,1024,1025,1144,1148,1439]:
            edge[y,:,:]=rng.integers(0,256,(2560,3),dtype=np.uint8)
        cls.images=[Image.fromarray(a) for a in [noise,stripes,edge]]
    def test_whole_bands(self):
        for src in self.images:
            full=src.resize((1280,720),Image.Resampling.LANCZOS);p=ExactBands(src)
            for b in ((0,0,1280,128),(0,512,1280,720)):
                self.assertEqual(p.crop(b).tobytes(),full.crop(b).tobytes())
            self.assertIsNone(p._complete)
    def test_original_panel_resampling(self):
        for src in self.images:
            full=src.resize((1280,720),Image.Resampling.LANCZOS);p=ExactBands(src)
            args=((640,73),Image.Resampling.BILINEAR);kw={'box':(0,574,1280,720)}
            self.assertEqual(p.convert('RGB').resize(*args,**kw).tobytes(),full.convert('RGB').resize(*args,**kw).tobytes())
            self.assertIsNone(p._complete)
    def test_random_crop_regions(self):
        rng=np.random.default_rng(996)
        for src in self.images:
            full=src.resize((1280,720),Image.Resampling.LANCZOS);p=ExactBands(src)
            for i in range(100):
                start,end=[(0,128),(512,720)][i%2]
                y=int(rng.integers(start,end));Y=int(rng.integers(y+1,end+1));x=int(rng.integers(0,1280));X=int(rng.integers(x+1,1281));b=(x,y,X,Y)
                self.assertEqual(p.crop(b).tobytes(),full.crop(b).tobytes())
            self.assertIsNone(p._complete)
    def test_full_fallback_semantics(self):
        src=self.images[0];p=ExactBands(src);full=src.resize((1280,720),Image.Resampling.LANCZOS)
        for b in [(0,127,42,129),(-3,0,90,100),(100,199,200,500),(1.1,5,12,50),(0,0,1280,720)]:
            self.assertEqual(p.crop(b).tobytes(),full.crop(b).tobytes())
        self.assertEqual(p.resize((37,29)).tobytes(),full.resize((37,29)).tobytes())
        self.assertEqual(p.convert('L').tobytes(),full.convert('L').tobytes())
        self.assertIsNotNone(p._complete)
    def test_unsupported(self):
        self.assertFalse(ExactBands.supported(Image.new('RGB',(1280,720))))
        self.assertFalse(ExactBands.supported(Image.new('L',(2560,1440))))
