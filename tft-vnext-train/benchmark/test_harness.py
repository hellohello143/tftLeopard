import copy,unittest,tempfile
from pathlib import Path
from PIL import Image
from common import *
from score import score,consensus,refs
from vision_candidate_adapter import experimental_candidate
HERE=Path(__file__).resolve().parent
class TestHarness(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m=read(HERE/'manifest.json');cls.t=read(HERE/'truth.json');cls.p=read(HERE/'rerun-original.json');cls.sha=digest(HERE/'manifest.json')
 def valid(self,p):return validate_predictions(p,self.m,self.sha)
 def test_source_counts(self):
  self.assertEqual(len(validate_manifest(self.m)),36);t=refs(self.m,self.t,self.sha);self.assertEqual(sum(v is None for v in t.values()),4)
 def test_reference_crosscheck_root(self):
  orig=refs(self.m,self.t,self.sha)
  rt=read(HERE.parent/'root-benchmark/frozen-ground-truth.json')
  expected={(r['source_sha256'],r['field'],tuple(r['roi_xyxy'])):r['manual_ground_truth'] for r in rt}
  self.assertEqual(len(expected),36)
  for r in self.m['rows']:self.assertEqual(orig[r['row_id']],expected[(r['source_sha256'],r['field'],tuple(r['roi_xyxy']))])
 def test_baseline(self):
  x=score(HERE/'rerun-original.json',HERE/'manifest.json',HERE/'truth.json')['overall']
  self.assertEqual((x['correct'],x['visible'],x['wrong_visible'],x['abstained_visible'],x['hidden_false_accepts']),(2,32,0,30,0))
 def test_legacy_alt_required(self):
  with self.assertRaises(ValueError):score(HERE/'archived-tuned.json',HERE/'manifest.json',HERE/'truth.json')
  x=score(HERE/'archived-tuned.json',HERE/'manifest.json',HERE/'truth.json',HERE/'tuned-manifest.json')
  self.assertEqual(x['changed_roi_count'],10);self.assertEqual(x['overall']['correct'],18);self.assertIsNone(x['overall']['hidden_false_accepts'])
 def test_mutated_predictions(self):
  changes=[lambda p:p['records'].append(copy.copy(p['records'][0])),lambda p:p['records'].pop(),lambda p:p['records'][0].update(roi_rgb_sha256='0'*64),lambda p:p['records'][0].update(source_sha256='0'*64),lambda p:p['records'][0].update(field='fake'),lambda p:p['records'][0].update(value='bad'),lambda p:p['records'][0].update(score=float('nan')),lambda p:p['records'][0].update(manual_ground_truth=1),lambda p:p['records'][0].update(future_pts=100),lambda p:p.update(manifest_sha256='0'*64),lambda p:p.update(artifacts={})]
  for c in changes:
   p=copy.deepcopy(self.p);c(p)
   with self.assertRaises(ValueError):self.valid(p)
 def test_tampered_manifest(self):
  m=copy.deepcopy(self.m);m['rows'][0]['roi_xyxy']=[0,0,2,2]
  with self.assertRaises(ValueError):validate_manifest(m)
  m=copy.deepcopy(self.m);m['rows'][0]['available_from_future_ms']=12
  with self.assertRaises(ValueError):validate_manifest(m)
 def test_hidden_false_accept(self):
  m=refs(self.m,self.t,self.sha);p=copy.deepcopy(self.p)
  r=next(r for r in p['records'] if m[r['row_id']] is None);r['value']=1
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'p.json';dump(f,p)
   x=score(f,HERE/'manifest.json',HERE/'truth.json')['overall']
   self.assertEqual(x['hidden_false_accepts'],1);self.assertEqual(x['correct'],2);self.assertAlmostEqual(x['precision_including_hidden'],2/3)
 def test_consensus_no_clone(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaises(ValueError):consensus(HERE/'manifest.json',[HERE/'rerun-original.json']*2,Path(td)/'p.json','same')
 def test_adapter(self):
  crop=Image.new('RGB',(10,10),(30,30,30));obs=dict(field='economy.gold',bbox_xyxy_px=[0,0,10,10],roi_rgb_sha256=pixel_digest(crop),status='unknown',reason='low_ocr_score',method='ocr')
  mock=lambda c,f: {'value':9,'score':.77,'reason':None}
  p=experimental_candidate(crop,obs,mock,{'model':'a'*64},source_sha256='b'*64,pts=1,time_base='1/30')
  self.assertEqual(p['value'],9);self.assertTrue(p['review_only']);self.assertIsNone(p['probability']);self.assertIsNone(p['available_ms']);self.assertEqual(obs['status'],'unknown')
  obs['reason']='declared_occlusion';self.assertIsNone(experimental_candidate(crop,obs,mock,{'model':'a'*64},source_sha256='b'*64,pts=1,time_base='1/30'))
  obs['reason']='low_ocr_score';obs['roi_rgb_sha256']='0'*64
  with self.assertRaises(ValueError):experimental_candidate(crop,obs,mock,{'model':'a'*64},source_sha256='b'*64,pts=1,time_base='1/30')
if __name__=='__main__':unittest.main(verbosity=2)
