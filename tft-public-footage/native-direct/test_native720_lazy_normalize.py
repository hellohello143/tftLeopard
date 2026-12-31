"""Generated-only high-raster exact pixels and fallback, no real media/weights."""
import unittest
import numpy as np
from PIL import Image
import native720_lazy_normalize_router as new
import native720_viewport_exact as old
class LazyNormalizeTest(unittest.TestCase):
    def test_proven_sizes_pixel_exact(self):
        rng=np.random.default_rng(123)
        for w,h in sorted(new.SUPPORTED):
            im=Image.fromarray(rng.integers(0,256,(h,w,3),dtype=np.uint8));full=im.resize((1280,720),Image.Resampling.LANCZOS);lazy=new.LazyNormalized(im)
            for lo,hi in new.BANDS: self.assertEqual(lazy.band(lo,hi).tobytes(),full.crop((0,lo,1280,hi)).tobytes())
            self.assertEqual(lazy.resize((640,73),Image.Resampling.BILINEAR,box=(0,574,1280,720)).tobytes(),full.resize((640,73),Image.Resampling.BILINEAR,box=(0,574,1280,720)).tobytes());self.assertFalse(lazy.audit()['full_normalization_materialized'])
    def test_middle_access_returns_real_full_raster(self):
        im=Image.new('RGB',(1920,1080),(50,90,120));lazy=new.LazyNormalized(im);self.assertEqual(lazy.crop((200,400,220,430)).tobytes(),im.resize((1280,720),Image.Resampling.LANCZOS).crop((200,400,220,430)).tobytes());self.assertTrue(lazy.audit()['full_normalization_materialized'])
    def test_unproven_scale_not_lazy(self):
        im=Image.new('RGB',(1600,900),(50,90,120))
        with self.assertRaises(ValueError):new.LazyNormalized(im)
        def fn(n):
            self.assertIsInstance(n,Image.Image);return {'status':'research_candidate_only','fields':{f:{'value':None,'roi':None,'attempts':[],'reason':'stub','accepted_game_state':None} for f in new.F},'game_state':None}
        self.assertEqual(new.predict_with(im,fn)['normalization_audit']['mode'],'full_unproven_scale')
    def test_unsupported_never_infers(self):
        z=new.predict_with(Image.new('RGB',(640,360)),lambda _:self.fail('unexpected inference'));self.assertEqual(z['normalization_audit']['mode'],'not_routed')
    def test_source_coordinate_output_parity(self):
        im=Image.new('RGB',(2560,1440),(50,90,120));b=[2,3,21,25]
        def fn(n):
            self.assertEqual(n.crop(b).getpixel((0,0)),(50,90,120));return {'status':'research_candidate_only','fields':{f:{'value':1,'roi':b,'attempts':[{'roi':b}],'reason':'stub','accepted_game_state':None} for f in new.F},'game_state':None}
        x=old.predict_with(im,fn);y=new.predict_with(im,fn);x.pop('elapsed_ms');y.pop('elapsed_ms');audit=y.pop('normalization_audit');self.assertEqual(x,y);self.assertFalse(audit['full_normalization_materialized'])
if __name__=='__main__':unittest.main()
