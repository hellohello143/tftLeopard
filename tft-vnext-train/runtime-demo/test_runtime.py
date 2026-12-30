import unittest,tempfile,pathlib
from PIL import Image
import ocr_runtime as r
class Tests(unittest.TestCase):
 def setup_obs(self,**kwargs):
  im=Image.new('RGB',(21,19));base=dict(source_sha='0'*64,roi=[0,0,21,19],layout=r.LAYOUT,visibility='visible_region_reviewed',source_class='synthetic_demo')
  base.update(kwargs);return im,base
 def test_integer_zero(self):
  im,b=self.setup_obs();a=r.observe(im,'economy.gold',lambda *x:{'value':0,'score':.8}, {},**b);self.assertEqual(a['value'],0);self.assertFalse(a['confirmed_gameplay']);self.assertEqual(a['roi_rgb_sha256'],r.rgbhash(im))
 def test_hidden_no_reader(self):
  im,b=self.setup_obs(visibility='unknown');a=r.observe(im,'economy.gold',lambda *x:self.fail('unknown visibility read'),{},**b);self.assertIsNone(a['value'])
 def test_geometry_and_type(self):
  im,b=self.setup_obs(layout='unknown');self.assertIsNone(r.observe(im,'economy.gold',lambda *x:self.fail('geometry read'),{},**b)['value'])
  im,b=self.setup_obs();self.assertIsNone(r.observe(im,'economy.gold',lambda *x:{'value':'0','score':.9},{},**b)['value'])
  self.assertIsNone(r.observe(im,'economy.gold',lambda *x:{'value':0,'score':float('nan')},{},**b)['value'])
 def test_rights_fail_closed(self):
  with self.assertRaises(ValueError):r.authorize(None,None,'0'*64)
  im,b=self.setup_obs(source_class='authorized_completed_local')
  with self.assertRaises(ValueError):r.observe(im,'economy.gold',lambda *x:self.fail('unauthorized read'),{},**b)
 def test_pin_mismatch(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/'x';p.write_bytes(b'wrong')
   with self.assertRaises(ValueError):r.pinned(pathlib.Path(td),[{'path':'x','sha256':'0'*64,'bytes':5}],['x'])
if __name__=='__main__':unittest.main()
