import hashlib,io,unittest
from PIL import Image
import numpy as np
from rail_gate import propose,PROFILE
def sample(rail=True,gaps=True,contrast=True,shift=(0,0)):
 x=np.full((525,1000),105,dtype=np.uint8)
 if rail:x[445,299:791]=210;x[447,299:791]=10
 for i in range(4):
  e=395+99*i
  if gaps:
   x[460:501,e:e+3]=10
   if not contrast:x[460:501,e-8:e+11]=10
 im=Image.fromarray(x).convert('RGB')
 dx,dy=shift
 big=Image.new('RGB',(1000+dx,525+dy));big.paste(im,(dx,dy))
 buf=io.BytesIO();big.save(buf,format='PNG');return buf.getvalue()
def run(raw,viewport=(0,0,1000,525),profile=PROFILE):
 return propose(raw,hashlib.sha256(raw).hexdigest(),reviewed_viewport=viewport,profile=profile)
class TestRail(unittest.TestCase):
 def test_synthetic_geometric_lookalike_never_semantic_truth(self):
  out=run(sample())
  self.assertEqual(len(out['slots']),5)
  self.assertEqual(out['slots'][0]['bbox_xyxy'],[299,450,395,525])
  self.assertEqual(out['shop_visibility'],'unknown');self.assertEqual(out['occupancy'],'unknown');self.assertIsNone(out['ownership'])
 def test_dark_gaps_only(self):self.assertFalse(run(sample(rail=False))['slots'])
 def test_rail_only(self):self.assertFalse(run(sample(gaps=False))['slots'])
 def test_flat_gap_neighborhood(self):self.assertFalse(run(sample(contrast=False))['slots'])
 def test_flat_canvas(self):self.assertFalse(run(sample(rail=False,gaps=False))['slots'])
 def test_unsupported_viewport_and_profile(self):
  raw=sample()
  for viewport in (None,(0,0,500,300),(0,0,1001,525)):
   self.assertFalse(run(raw,viewport)['slots'])
  self.assertFalse(run(raw,profile=None)['slots'])
 def test_explicit_offset(self):
  out=run(sample(shift=(30,11)),(30,11,1030,536))
  self.assertEqual(out['slots'][0]['bbox_xyxy'],[329,461,425,536])
 def test_source_sha_binding(self):
  with self.assertRaises(ValueError):propose(sample(),'0'*64,reviewed_viewport=(0,0,1000,525),profile=PROFILE)
