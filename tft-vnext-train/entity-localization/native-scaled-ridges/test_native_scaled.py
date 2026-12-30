import io,unittest,hashlib
from PIL import Image,ImageDraw
from native_ridge import locate
from highres_frame import run
def image_bytes(im):b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
class Test(unittest.TestCase):
 def test_blank_and_unsupported(self):
    self.assertEqual(locate(Image.new('RGB',(1280,720),'gray')),[])
    self.assertEqual(locate(Image.new('RGB',(640,360),'gray')),[])
 def test_scale_marker(self):
    im=Image.new('RGB',(1280,720),(100,90,90));d=ImageDraw.Draw(im);d.rectangle((588,240,638,243),fill=(30,200,40));r=locate(im);self.assertTrue(any(abs(q['source_ridge_point'][0]-613)<12 and abs(q['source_ridge_point'][1]-241)<4 for q in r));self.assertTrue(all(q['identity'] is None and q['holder'] is None for q in r))
 def test_source_contract(self):
    im=Image.new('RGB',(1280,720),(90,90,90));d=ImageDraw.Draw(im);d.rectangle((588,240,638,244),fill=(30,230,40));b=image_bytes(im)
    self.assertEqual(run(b)['candidates'],[])
    for m in ['halfscale','native_scale']:
        r=run(b,'board_verified',m);self.assertEqual(r['source_sha256'],hashlib.sha256(b).hexdigest());self.assertFalse(r['state_write']);self.assertTrue(r['candidates']);self.assertTrue(all(not q['foot_contact_observed'] and q['occupancy']=='unknown' and q['unit_id'] is None and q['cell'] is None for q in r['candidates']))
 def test_cap(self):
    with self.assertRaises(ValueError):run(b'ignore',cap=0)
if __name__=='__main__':unittest.main()
