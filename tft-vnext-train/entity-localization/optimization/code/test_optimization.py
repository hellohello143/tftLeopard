"""Generated-only parity tests. No private source files needed."""
from pathlib import Path
import sys,unittest
import numpy as np
from scipy import ndimage
HERE=Path(__file__).resolve().parent;V2=HERE.parents[1]/'v2';sys.path.insert(0,str(V2))
import localize
from weights import load
from synthetic import draw_scene
from predict_frame import run_mode
import optimized_proposals_v2 as fast
class Parity(unittest.TestCase):
 def test_morphology_random_and_edges(self):
  rng=np.random.default_rng(20261230)
  masks=[np.zeros((5,6),bool),np.ones((5,6),bool)]
  for shape in [(1,1),(1,2),(2,1),(5,6),(17,13),(640,640)]:
   for prob in (.01,.2,.5,.8,.99):masks.append(rng.random(shape)<prob)
  for mask in masks:
   old=ndimage.binary_closing(ndimage.binary_opening(mask,structure=np.ones((1,4),bool)),structure=np.ones((1,3),bool))
   self.assertTrue(np.array_equal(old,fast.fast_horizontal_morphology(mask)))
 def test_empty_and_tiny(self):
  for hw in [(1,1),(2,3),(640,640)]:
   x=np.zeros((*hw,3),np.uint8);a,b=localize.get_candidates(x);c,d=fast.get_candidates(x)
   self.assertEqual(a.shape,c.shape);self.assertEqual(b,d)
 def test_optional_sidecar_refusals(self):
  import hashlib
  from opt_in_adapter import candidate_sidecar
  rgb=np.zeros((640,640,3),np.uint8);model,cut=load(V2/'weights.npz');h=hashlib.sha256(b'RGB:640x640:'+rgb.tobytes()).hexdigest()
  p=candidate_sidecar(rgb,model,cut,source_sha256='a'*64,source_rgb_sha256=h,model_sha256='b'*64,profile_sha256='c'*64)
  self.assertTrue(p['candidate_only']);self.assertFalse(p['confirmed_gameplay']);self.assertFalse(p['training_or_publication_authorized'])
  with self.assertRaises(ValueError):candidate_sidecar(rgb[:360],model,cut,source_sha256='a'*64,source_rgb_sha256=h,model_sha256='b'*64,profile_sha256='c'*64)
  with self.assertRaises(ValueError):candidate_sidecar(rgb,model,cut,source_sha256='a'*64,source_rgb_sha256='d'*64,model_sha256='b'*64,profile_sha256='c'*64)
 def test_generated_parity(self):
  model,cut=load(V2/'weights.npz')
  for s in (981015,981016,981017):
   rgb,_=draw_scene(s,'challenge');x,a=localize.get_candidates(rgb);y,b=fast.get_candidates(rgb)
   self.assertEqual(a,b);self.assertTrue(np.allclose(x,y,rtol=0,atol=5e-5))
   self.assertTrue(np.array_equal(fast.predict_forest_vectorized(model['classifier'],y),model['classifier'].predict_proba(y)))
   self.assertEqual(run_mode(rgb,model,cut,'learned-marker-heuristic-body'),fast.detect_hybrid(rgb,model,cut))
if __name__=='__main__':unittest.main(verbosity=2)
