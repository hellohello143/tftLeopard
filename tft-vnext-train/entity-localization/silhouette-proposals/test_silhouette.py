import io,unittest,hashlib
from PIL import Image
from silhouette import locate
from combine import run,candidates
from highres_transfer import run as high
from audit_dev import fixture,match
class Tests(unittest.TestCase):
 def data(self,im):
    b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
 def test_uniform_no_regions(self):
    self.assertFalse(locate(Image.new('RGB',(640,360),(100,100,100)),8))
 def test_markerless_fixture(self):
    im,rr=fixture(900);a=locate(im,8);self.assertEqual(len(match([v['bbox_xyxy_px'] for v in a],[v['xyxy'] for v in rr])),5)
 def test_unknown_scene(self):
    im,_=fixture(900);self.assertFalse(run(self.data(im),'mixed24','unknown')['candidates'])
 def test_native_coords_and_no_facts(self):
    im,_=fixture(900);q=run(self.data(im),'mixed24','board_verified');self.assertLessEqual(len(q['candidates']),24);self.assertFalse(q['state_write']);self.assertIsNone(q['canonical_state'])
    for x in q['candidates']:
       l,t,r,b=x['bbox_xyxy_px'];self.assertTrue(0<=l<r<=640 and 0<=t<b<=360);self.assertIsNone(x['identity']);self.assertEqual(x['occupancy'],'unknown');self.assertFalse(x['foot_contact_observed'])
 def test_exact_transfer(self):
    im,_=fixture(900);big=im.resize((1280,720),Image.Resampling.NEAREST);raw=self.data(big);q=high(raw,'silhouette8','board_verified');rr=candidates(big.resize((640,360),Image.Resampling.BILINEAR),'silhouette8','board_verified')
    self.assertEqual(q['source_sha256'],hashlib.sha256(raw).hexdigest());self.assertEqual([v['bbox_xyxy_px'] for v in q['candidates']],[[2*z for z in v['bbox_xyxy_px']] for v in rr]);self.assertFalse(q['state_write'])
 def test_unsupported_geometry(self):self.assertFalse(high(self.data(Image.new('RGB',(100,100))),'mixed24','board_verified')['candidates'])
if __name__=='__main__':unittest.main()
