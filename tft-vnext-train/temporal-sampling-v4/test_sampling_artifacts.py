import hashlib,json,unittest
from pathlib import Path
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class SamplingArtifacts(unittest.TestCase):
 def test_policy_and_model_digests(self):
    p=json.loads((P/"results/scheduling-policy.json").read_text());r=json.loads((P/"results/benchmark.json").read_text())
    self.assertEqual(r["policy_sha256"],sha(P/"results/scheduling-policy.json"));self.assertEqual(p["plan_sha256"],sha(P/"plan.json"))
    self.assertEqual(p["base_model_sha256"],sha(P.parent/"temporal-gap-v2/results/model.json"))
    self.assertEqual(p["field_model_sha256"],sha(P.parent/"temporal-chain-v3/results/field-model.json"))
    self.assertEqual(p["event_model_sha256"],sha(P.parent/"temporal-chain-v3/results/event-model.json"))
 def test_selected_thresholds_match_preregistered_development_rule(self):
    p=json.loads((P/"results/scheduling-policy.json").read_text())
    for b,t in p["selected_thresholds"].items():
        opts=[]
        for th in p["design"]["scout_threshold_grid"]:
            x=p["development_grid"][f"{b}:{th}"]
            if x["cost_units_per_second"]<=float(b)+.05:opts.append((x["supported"],-x["cost_units_per_second"],th))
        self.assertEqual(t,max(opts)[2])
 def test_result_no_unsafe_and_no_confirmed_cause(self):
    r=json.loads((P/"results/benchmark.json").read_text())
    for h in r["holdouts"].values():
        for v in h["policies"].values():
            for m in v["field_models"].values():
                z=m["overall"];self.assertEqual(z["unsafe_accepted"],0);self.assertEqual(z["unsafe_missing"],0);self.assertLessEqual(z["correct"],h["dense_human_visible_fields"])
            for ev in v["events"].values():self.assertEqual(ev["action_confirmed"],0)
            self.assertEqual(v["events"]["verified_policy"]["predicted"],0)
 def test_cost_includes_scout_and_subsets(self):
    r=json.loads((P/"results/benchmark.json").read_text())
    for h in r["holdouts"].values():
        for n,v in h["policies"].items():
            s=v["schedule"];self.assertLessEqual(s["recognitions"],h["dense_frames"]);self.assertAlmostEqual(s["cost_units"],s["recognitions"]+.05*s["scout_samples"])
            self.assertEqual(s["scout_samples"],h["dense_frames"] if n.startswith("adaptive") else 0)
if __name__=="__main__":unittest.main()
