import hashlib,json,unittest
from pathlib import Path
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class ArtifactTests(unittest.TestCase):
 def test_checkpoint_and_plan_digests(self):
    p=json.loads((P/"results/policy.json").read_text());r=json.loads((P/"results/benchmark.json").read_text())
    self.assertEqual(r["policy_sha256"],sha(P/"results/policy.json"));self.assertEqual(p["plan_sha256"],sha(P/"plan.json"))
    self.assertEqual(p["base_model_sha256"],sha(P.parent/"temporal-gap-v2/results/model.json"));self.assertEqual(p["field_model_sha256"],sha(P.parent/"temporal-chain-v3/results/field-model.json"))
    self.assertEqual(p["event_model_sha256"],sha(P.parent/"temporal-chain-v3/results/event-model.json"));self.assertEqual(p["previous_policy_sha256"],sha(P.parent/"temporal-sampling-v4/results/scheduling-policy.json"))
 def test_dev_selection_preregistered(self):
    p=json.loads((P/"results/policy.json").read_text());cap=p["fixed5_development"]["cost_per_second"]+.03
    candidates=[]
    for k,v in p["grid"].items():
        if v["cost_per_second"]<=cap:
            a,b,c=map(float,k.split(":"));candidates.append((v["supported"],-v["cost_per_second"],a,-b,c,(a,b,c)))
    x=max(candidates)[-1];z=p["selected"];self.assertEqual(x,(z["scout_threshold"],z["missing_fraction_backoff"],z["idle_credit"]))
 def test_budget_and_counts(self):
    r=json.loads((P/"results/benchmark.json").read_text())
    for h in r["holdouts"].values():
        for n in ("reserve_backoff","reserve_uniform_no_scout"):
            z=h["policies"][n]["schedule"];self.assertLessEqual(z["recognitions"],.45*h["dense_frames"]+h["episodes"]+1e-8)
            self.assertEqual(z["reserved_base"]+z["reserved_extra"],z["recognitions"])
            self.assertAlmostEqual(z["cost_units"],z["recognitions"]+.05*z["scout_samples"])
 def test_no_unsafe_or_promoted_causes(self):
    r=json.loads((P/"results/benchmark.json").read_text())
    for h in r["holdouts"].values():
        for v in h["policies"].values():
            for f in v["fields"].values():
                z=f["overall"];self.assertEqual(z["unsafe_accepted"],0);self.assertEqual(z["unsafe_missing"],0)
            for m in v["events"].values():self.assertEqual(m["action_confirmed"],0)
            self.assertEqual(v["events"]["verified_policy"]["predicted"],0)
if __name__=="__main__":unittest.main()
