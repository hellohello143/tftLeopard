import json,hashlib,unittest
from pathlib import Path
from PIL import Image
import joblib
from regional import NEW,regional_candidate
from render import SPLITS,generate
P=Path(__file__).resolve().parent
class RegionalTest(unittest.TestCase):
 def test_separate_families(self):
  groups=list(SPLITS.values())+list(NEW.values())
  for i,r in enumerate(groups):
   for j in range(i):
    s=groups[j]
    self.assertFalse(set(range(r[0],r[0]+r[1]))&set(range(s[0],s[0]+s[1])))
    self.assertFalse(set(range(r[2],r[3]))&set(range(s[2],s[3])))
 def test_frozen(self):
  d=P/'regional';m=json.loads((d/'manifest.json').read_text())
  self.assertEqual(m['regional_weight_sha256'],hashlib.sha256((d/'regional-gate.joblib').read_bytes()).hexdigest())
  self.assertEqual(m['base_weight_sha256'],hashlib.sha256((P/'layout-gate.joblib').read_bytes()).hexdigest())
  self.assertEqual(m['sample_sha256'],hashlib.sha256((d/'samples.jsonl').read_bytes()).hexdigest())
  self.assertEqual(m['real_training_frames'],0)
 def test_regional_manifest_schema(self):
  from jsonschema import Draft202012Validator
  d=P/'regional'
  v=Draft202012Validator(json.loads((d/'sample.schema.json').read_text()))
  counts={}
  for line in (d/'samples.jsonl').read_text().splitlines():
   row=json.loads(line);v.validate(row);s=row['split'];counts[s]=counts.get(s,0)+1
   if row['states']['shop'] in ('absent','obscured'):self.assertIsNone(row['shop_slot_occupied'])
   elif row['states']['shop']=='empty':self.assertEqual(row['shop_slot_occupied'],[False]*5)
  self.assertEqual(counts,{s:v[1] for s,v in NEW.items()})
 def test_infer(self):
  b=joblib.load(P/'layout-gate.joblib');m=joblib.load(P/'regional/regional-gate.joblib')
  out=regional_candidate(b,m,Image.new('RGB',(640,360)))
  for f,c in out.items():
   self.assertIsNone(c['accepted_game_state'])
   if c['visibility_candidate']=='withheld':self.assertIsNone(c['occupancy_candidate']);self.assertIsNone(c['proposal_xyxy'])
if __name__=='__main__':unittest.main()
