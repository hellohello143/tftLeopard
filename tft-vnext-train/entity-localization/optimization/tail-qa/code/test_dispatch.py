import unittest,sys
from pathlib import Path
import numpy as np
from runtime_dispatch import FrozenEntityRunner,sha_bytes
HERE=Path(__file__).resolve().parent;V2=HERE.parents[2]/'v2'
class D(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  # Actual synthetic checkpoint, generated images only.
  from synthetic import draw_scene
  cls.rgb=draw_scene(981015,'challenge')[0]
  cls.path=V2/'weights.npz';cls.hash=sha_bytes(cls.path.read_bytes())
 def runner(self,**kw):return FrozenEntityRunner(self.path,self.hash,**kw)
 def obs(self,r,**kw):
  args=dict(source_sha256='a'*64,profile_sha256='b'*64,source_class='generated_fixture')
  args.update(kw);return r.observe(self.rgb,**args)
 def test_cache_exact_and_time_rebinding(self):
  r=self.runner();a=self.obs(r,source_pts={'pts':1,'timebase':'1/30'});b=self.obs(r,source_pts={'pts':2,'timebase':'1/30'})
  self.assertEqual(b['cache_status'],'exact_scoped_cache_hit');self.assertEqual(a['candidates'],b['candidates']);self.assertNotEqual(a['source_pts'],b['source_pts'])
  self.assertFalse(b['confirmed_gameplay']);self.assertFalse(b['training_or_publication_authorized'])
 def test_cache_mutation_cannot_poison(self):
  r=self.runner();a=self.obs(r);self.assertTrue(a['candidates']);a['candidates'][0]['entity_kind']='fake'
  b=self.obs(r);self.assertEqual(b['candidates'][0]['entity_kind'],'unknown')
 def test_scope_and_bounds(self):
  r=self.runner(max_entries=1);self.obs(r);self.obs(r,source_sha256='c'*64)
  self.assertEqual(r.metrics()['entries'],1);self.assertEqual(r.metrics()['evictions'],1)
  p=self.obs(r,source_sha256='a'*64);self.assertEqual(p['cache_status'],'computed')
 def test_revocation_blocks_cached_hit(self):
  r=self.runner();active=True
  def check(h,g):return active
  self.obs(r,source_class='authorized_completed_local',grant_id='g',grant_check=check)
  active=False
  with self.assertRaises(PermissionError):self.obs(r,source_class='authorized_completed_local',grant_id='g',grant_check=check)
  self.assertEqual(r.metrics()['entries'],0)
 def test_invalid_geometry_and_weight_pin(self):
  r=self.runner();p=r.observe(self.rgb[:360],source_sha256='a'*64,profile_sha256='b'*64,source_class='generated_fixture')
  self.assertEqual(p['status'],'withheld')
  with self.assertRaises(ValueError):FrozenEntityRunner(self.path,'0'*64)
if __name__=='__main__':unittest.main(verbosity=2)
