import hashlib,json,unittest
import importlib.util
from pathlib import Path
import numpy as np
from render import generate,SPLITS,FIELDS
from model import candidate,FEATURE_VERSION
from PIL import Image
P=Path(__file__).resolve().parent
class StubClassifier:
 def __init__(self,classes,p):self.classes_=np.asarray(classes);self.p=p
 def predict_proba(self,X):return np.array([self.p])
class StubReg:
 def predict(self,X):return np.array([[.1,.1,.2,.2]])
class TestGate(unittest.TestCase):
 def test_generator_reproducible(self):
  a,r=generate('test',20);b,s=generate('test',20);self.assertEqual(a.tobytes(),b.tobytes());self.assertEqual(r,s)
 def test_partitions(self):
  pools=[]
  for s,(start,n,lo,hi) in SPLITS.items(): 
   pools.append((set(range(start,start+n)),set(range(lo,hi))))
   for i in (0,1,n-1):
    _,r=generate(s,i);self.assertTrue(lo<=r['style_family']<hi);self.assertTrue(start<=r['rng_seed']<start+n)
  for i in range(len(pools)):
   for j in range(i):self.assertFalse(pools[i][0]&pools[j][0]);self.assertFalse(pools[i][1]&pools[j][1])
 def test_hidden_is_not_empty(self):
  model=dict(feature_version=FEATURE_VERSION,classifiers={f:StubClassifier(['absent','visible'],[.95,.05]) for f in FIELDS if f!='shop'},localizers={f:StubReg() for f in FIELDS},thresholds={f:{'visibility':.8,'occupancy':.9} for f in FIELDS})
  for p in ([.8,.1,.1],[.1,.1,.8],[.2,.6,.2]):
   model['classifiers']['shop']=StubClassifier(['absent','empty','obscured'],p)
   r=candidate(model,Image.new('RGB',(300,180)))['shop'];self.assertIsNone(r['occupancy_candidate']);self.assertIsNone(r['proposal_xyxy']);self.assertIsNone(r['accepted_game_state'])
  model['classifiers']['shop']=StubClassifier(['absent','empty','obscured'],[.01,.98,.01])
  r=candidate(model,Image.new('RGB',(300,180)))['shop'];self.assertEqual(r['occupancy_candidate'],'empty');self.assertIsNone(r['accepted_game_state'])
 def test_manifest_rows(self):
  m=json.loads((P/'manifest.json').read_text())
  self.assertEqual(hashlib.sha256((P/'samples.jsonl').read_bytes()).hexdigest(),m['samples_sha256'])
  self.assertEqual(hashlib.sha256((P/'layout-gate.joblib').read_bytes()).hexdigest(),m['weights_sha256'])
  found=set(); states=set(); counts={}
  for line in (P/'samples.jsonl').read_text().splitlines():
   r=json.loads(line); self.assertNotIn(r['sample_id'],found);found.add(r['sample_id']);counts[r['split']]=counts.get(r['split'],0)+1
   for f in FIELDS:
    s=r['states'][f];b=r['boxes_xyxy'][f];self.assertEqual(s in ('absent','obscured'),b is None)
    if b is not None:self.assertTrue(0<=b[0]<b[2]<=1 and 0<=b[1]<b[3]<=1)
   s=r['states']['shop'];states.add(s);slots=r['shop_slot_occupied']
   if s=='empty':self.assertEqual(slots,[False]*5)
   elif s=='occupied':self.assertEqual(slots,[True]*5)
   elif s=='partial':self.assertTrue(any(slots) and not all(slots))
   else:self.assertIsNone(slots)
  self.assertEqual(counts,m['counts']);self.assertEqual(states,{'empty','occupied','partial','absent','obscured'})
 def test_schema(self):
  if not importlib.util.find_spec('jsonschema'):self.skipTest('optional JSON schema validator')
  from jsonschema import Draft202012Validator
  schema=json.loads((P/'sample.schema.json').read_text());v=Draft202012Validator(schema)
  for line in (P/'samples.jsonl').read_text().splitlines():v.validate(json.loads(line))
 def test_frozen_historical_scope(self):
  p=P/'historical-results.json'
  if not p.exists():self.skipTest('historical inputs optional')
  r=json.loads(p.read_text());m=json.loads((P/'manifest.json').read_text());self.assertEqual(r['weight_sha256'],m['weights_sha256'])
  self.assertEqual(len(r['targets']),36);self.assertEqual(len(r['shop_unscored']),12);self.assertTrue(all(t['shop_gt'] is None for t in r['shop_unscored']));self.assertTrue(all(t['accepted_game_state'] is None for t in r['targets']))
if __name__=='__main__':unittest.main()
