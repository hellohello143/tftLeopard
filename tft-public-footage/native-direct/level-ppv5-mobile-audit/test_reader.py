import tempfile,unittest
from pathlib import Path
from PIL import Image
import numpy as np
import v5_reader as m
class FakeSession:
 def __init__(self,y):self.y=y
 def run(self,n,x):
    a=x['x']
    assert a.shape==(1,3,48,320)
    assert np.all(a[:,:,:,192:]==0)
    assert a[0,0,0,0]<a[0,2,0,0] # BGR from red RGB
    return [self.y]
class ReaderTests(unittest.TestCase):
 def test_pin_rejects_wrong_file(self):
    with tempfile.TemporaryDirectory() as d:
      (Path(d)/'inference.yml').write_text('wrong bytes')
      with self.assertRaises(ValueError):m.verified(d,'inference.yml')
 def test_duplicate_ctc_and_blank(self):
    o=np.eye(3,dtype=np.float32)[[1,1,0,1,2]][None]
    r=m.FixedPad(FakeSession(o),['','X','9'])
    self.assertEqual(r.read(Image.new('RGB',(4,1),(240,100,10))),('XX9',1.0))
 def test_bad_output_rejected(self):
    o=np.ones((1,4,3),np.float32)
    with self.assertRaises(ValueError):m.FixedPad(FakeSession(o),['','X','9']).read(Image.new('RGB',(4,1),(240,100,10)))
 def test_mismatching_vocabulary_rejected(self):
    o=np.ones((1,4,5),np.float32)/5
    with self.assertRaises(ValueError):m.FixedPad(FakeSession(o),['','X','9']).read(Image.new('RGB',(4,1),(240,100,10)))
if __name__=='__main__':unittest.main()
