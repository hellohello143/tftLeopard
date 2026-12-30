import json,hashlib,unittest
from pathlib import Path
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class ArtifactTests(unittest.TestCase):
 def test_frozen_hashes(self):
    c=json.loads((P/"results/model.json").read_text());r=json.loads((P/"results/benchmark.json").read_text())
    self.assertEqual(c["plan_sha256"],sha(P/"plan.json"));self.assertEqual(c["cost_profile_sha256"],sha(P/"cost-profile.json"));self.assertEqual(r["model_sha256"],sha(P/"results/model.json"))
    self.assertLess(c["model"]["portable_numeric_error_2000"],1e-9)
 def test_matched_cost_no_unsafe(self):
    r=json.loads((P/"results/benchmark.json").read_text())
    for h in r["holdouts"].values():
        for v in h["policies"].values():
            self.assertLessEqual(v["schedule"]["measured_proxy_ms"],v["schedule"]["fixed5_budget_ms"]+1e-6)
            for p,f in v["field_models"].items():
                z=f["overall"];self.assertEqual(z["unsafe_accepted"],0);self.assertEqual(z["unsafe_missing"],0)
                self.assertEqual(sum(g["correct"] for g in f["groups"].values()),z["correct"])
                self.assertEqual(sum(g["dense_visible"] for g in f["groups"].values()),z["dense_visible"])
            for p,e in v["events"].items():self.assertEqual(e["overall"]["confirmed"],0)
 def test_profile_scope(self):
    c=json.loads((P/"cost-profile.json").read_text())
    self.assertGreater(c["unit_slot"]["n"],0);self.assertGreater(c["item_slot"]["n"],0)
    self.assertIn("candidate",c["unit_slot"]["scope"]);self.assertIn("not item catalog",c["item_slot"]["scope"])
if __name__=="__main__":unittest.main()
