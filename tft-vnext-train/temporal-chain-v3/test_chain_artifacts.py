import hashlib,json,unittest
from pathlib import Path
from infer_chain import infer
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class ArtifactTests(unittest.TestCase):
 def load(self):return (json.loads((P/"results/field-model.json").read_text()),json.loads((P/"results/event-model.json").read_text()),json.loads((P/"results/benchmark.json").read_text()))
 def test_checkpoint_digests_and_splits(self):
    f,e,r=self.load();base=P.parent/"temporal-gap-v2/results/model.json"
    self.assertEqual(f["base_model_sha256"],sha(base));self.assertEqual(e["base_model_sha256"],sha(base));self.assertEqual(e["field_model_sha256"],sha(P/"results/field-model.json"))
    self.assertEqual(r["field_model_sha256"],sha(P/"results/field-model.json"));self.assertEqual(r["event_model_sha256"],sha(P/"results/event-model.json"));self.assertEqual(f["plan_sha256"],sha(P/"plan.json"))
    self.assertTrue(set(r["holdouts"]).isdisjoint(set(f["train_digests"])|set(f["cal_digests"])|set(e["train_cal_digests"])))
    self.assertLess(f["model"]["portable_numeric_error_2000"],1e-9)
 def test_no_unsafe_or_confirmed(self):
    f,e,r=self.load()
    for v in r["holdouts"].values():
        for m in v["field_models"].values():
            self.assertEqual(m["overall"]["unsafe_accepted"],0);self.assertEqual(m["overall"]["unsafe_missing"],0)
        for m in v["event_models"].values():
            self.assertEqual(m["action_confirmed"],0);self.assertEqual(m["event_confirmed"],0)
    for n,p in e["event_policies"].items():
        if p["status"]=="unsupported_on_calibration":
            for v in r["holdouts"].values():self.assertEqual(v["event_models"]["permissive_"+n+"_verifier"]["predicted"],0)
 def test_demo_label_free_repeat(self):
    f,e,_=self.load();b=json.loads((P.parent/"temporal-gap-v2/results/model.json").read_text());a=json.loads((P/"demo-sensor.jsonl").read_text())
    x=list(infer(a,b,f,e));y=[json.loads(l) for l in (P/"demo-candidates.jsonl").read_text().splitlines()]
    self.assertEqual(x,y);self.assertGreater(sum(len(r["event_candidates"]) for r in x),0)
    for r in x:
        for z in r["event_candidates"]:
            self.assertFalse(z["event_confirmed"]);self.assertFalse(z["action_confirmed"]);self.assertFalse(z["event_verifier_retained"])
        for z in r["observations"].values():
            if z["status"]=="candidate":self.assertTrue(all(p["pts"]<=r["pts"] for p in z["evidence"]))
if __name__=="__main__":unittest.main()
