"""Frozen result/model coherence and heldout regression checks."""
import hashlib,json,unittest
from pathlib import Path
from gap_simulate import BASE
from infer_gap import infer
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class ArtifactTests(unittest.TestCase):
 def test_hashes_and_gate_order(self):
  card=json.loads((P/"results/model.json").read_text());report=json.loads((P/"results/benchmark.json").read_text())
  self.assertEqual(card["plan_sha256"],sha(P/"plan.json"));self.assertEqual(report["model_sha256"],sha(P/"results/model.json"))
  self.assertEqual(card["previous_model_sha256"],sha(BASE/"rich-results/model.json"))
  self.assertTrue(set(card["train_digests"]).isdisjoint(set(card["cal_digests"])))
  tests={**report["prior_frozen_replay"],**report["new_holdout"]};self.assertTrue(set(tests).isdisjoint(set(card["train_digests"])|set(card["cal_digests"])))
  for name in ("expanded_original_rich_strict","expanded_gap_aware_strict","expanded_gap_aware_high"):
   self.assertLess(card["models"][name]["json_export_max_probability_error_2000_train_rows"],1e-9)
 def test_previous_checkpoint_counts_reproduced(self):
  a=json.loads((BASE/"rich-results/benchmark.json").read_text())["holdouts"];b=json.loads((P/"results/benchmark.json").read_text())["prior_frozen_replay"]
  for split,r in b.items():
   for old,new in (("rich_gbm_causal_strict","previous_rich_strict"),("rich_gbm_causal_balanced","previous_rich_balanced")):
    for k in ("correct","accepted","eligible","ineligible"):
     self.assertEqual(a[split]["models"][old]["overall"][k],r["models"][new]["overall"][k])
 def test_all_reported_no_unsafe_or_confirmed_causes(self):
  r=json.loads((P/"results/benchmark.json").read_text())
  for bucket in ("prior_frozen_replay","new_holdout"):
   for v in r[bucket].values():
    for m in v["models"].values():
     self.assertEqual(m["overall"]["unsafe_accepted"],0);self.assertEqual(m["overall"]["unsafe_missing"],0);self.assertEqual(m["events"]["confirmed_causes"],0)
 def test_demo_replay_exact(self):
  card=json.loads((P/"results/model.json").read_text());e=json.loads((P/"demo-sensor.jsonl").read_text())
  out=list(infer(e,card,"expanded_gap_aware_strict"));stored=[json.loads(l) for l in (P/"demo-candidates.jsonl").read_text().splitlines()]
  self.assertEqual(out,stored)
  for row in out:
   for o in row["observations"].values():
    if o.get("reason")=="visible_ocr_no_candidate":self.assertIsNone(o["value"])
    if o["status"]=="candidate":self.assertTrue(all(p["pts"]<=row["pts"] for p in o["evidence"]))
if __name__=="__main__":unittest.main()
