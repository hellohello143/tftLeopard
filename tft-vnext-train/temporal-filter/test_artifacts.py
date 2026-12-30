"""Frozen model/report/fixture integrity and causal feature regression."""
import copy,hashlib,json,unittest
from pathlib import Path
from simulate import FIELDS,SEEDS,SIZES,episode
from temporal import FeatureStream,Observer,BASE_FEATURES,TIME_FEATURES,RICH_FEATURES,probability
from infer import infer,verify_episode
from test_temporal import f,RULE
P=Path(__file__).resolve().parent
class Artifacts(unittest.TestCase):
    def test_episode_seeds_disjoint(self):
        all_seeds=[seed+i*9973 for split,seed in SEEDS.items() for i in range(SIZES[split])]
        self.assertEqual(len(all_seeds),len(set(all_seeds)))
    def test_fixture_sensor_gold_separate(self):
        for p in (P/"fixtures").glob("*.jsonl"):
            if p.name.endswith("-gold.jsonl"):continue
            e=json.loads(p.read_text().splitlines()[0]);verify_episode(e);self.assertNotIn("gold",e)
            g=json.loads(p.with_name(p.stem+"-gold.jsonl").read_text().splitlines()[0])
            self.assertEqual(g["episode_id"],e["episode_id"]);self.assertEqual(len(g["gold"]),len(e["frames"]))
    def test_frozen_model_report_digests(self):
        for d in ("initial-results","final-results","rich-results"):
            path=P/d/"model.json"
            if not path.exists():continue
            report_path=P/d/"benchmark.json"
            if not report_path.exists():continue
            report=json.loads(report_path.read_text())
            self.assertEqual(report["model_sha256"],hashlib.sha256(path.read_bytes()).hexdigest())
    def test_event_model_digest(self):
        for event_dir,base_dir in (("event-results","final-results"),("rich-event-results","rich-results")):
            p=P/event_dir/"event-model.json"
            if not p.exists():continue
            model=json.loads(p.read_text());r=json.loads((p.parent/"event-benchmark.json").read_text())
            self.assertEqual(r["event_model_sha256"],hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertEqual(model["base_model_sha256"],hashlib.sha256((P/base_dir/"model.json").read_bytes()).hexdigest())
    def test_rich_feature_prefix_and_dims(self):
        frames=[f(100),f(300),f(500,"2",cue=[("income",.99)]),f(700,"2")]
        a=FeatureStream("causal_rich");b=FeatureStream("causal_rich")
        for x,y in zip(frames[:-1],frames[:-1]):
            z1=a.transform(x);z2=b.transform(y);self.assertEqual(z1,z2)
            for r in z1[0]["gold"]:
                self.assertEqual(len(r["x"]),len(BASE_FEATURES+TIME_FEATURES+RICH_FEATURES))
        a.transform(frames[-1]);b.transform(f(700,"90"))
    def test_rich_cues_and_context_evidence(self):
        model={"mode":"causal_rich","score_type":"raw"}
        o,_=Observer(model,.9).step(f(100,cue=[("income",.99)]))
        self.assertEqual(o["gold"]["auxiliary_cue_evidence"][0]["pts"],100)
        self.assertEqual(o["gold"]["context_ref"]["pts"],100)
        self.assertEqual(o["gold"]["context_ref"]["visibility_by_field"]["item"],"hidden")
    def test_actual_inference_label_free(self):
        c=json.loads((P/"final-results"/"model.json").read_text())
        e=json.loads((P/"fixtures"/"test.jsonl").read_text().splitlines()[0])
        rows=list(infer(e,c));self.assertEqual(len(rows),len(e["frames"]))
        for row in rows:
            for event in row["events"]:
                self.assertFalse(event["action_confirmed"])
                self.assertTrue(all(r["pts"]<=row["pts"] and r["source_sha256"]==row["source_sha256"] for r in event["evidence"]))
    def test_verifier_attach_preserves_candidates_no_confirmed_causes(self):
        path=P/"rich-event-results"/"event-model.json"
        if not path.exists():self.skipTest("optional rich event artifact")
        c=json.loads((P/"rich-results"/"model.json").read_text());ec=json.loads(path.read_text());e=json.loads((P/"demo"/"sensor.jsonl").read_text())
        plain=list(infer(e,c,"rich_gbm_causal_balanced"));annotated=list(infer(e,c,"rich_gbm_causal_balanced",ec))
        self.assertGreater(sum(len(r["events"]) for r in plain),0)
        for a,b in zip(plain,annotated):
            self.assertEqual(len(a["events"]),len(b["events"]))
            for p,q in zip(a["events"],b["events"]):
                self.assertFalse(q["action_confirmed"]);self.assertEqual(q["old"],p["old"]);self.assertEqual(q["new"],p["new"]);self.assertIn("verifier_retained",q)
    def test_model_tree_numeric_parity_certified(self):
        p=P/"rich-results"/"model.json"
        if not p.exists():self.skipTest("optional rich artifact")
        card=json.loads(p.read_text())
        for m in card["models"].values():
            if m.get("score_type")!="hist_gbm":continue
            self.assertLess(m["json_export_max_probability_error_2000_train_rows"],1e-9)
            for tree in m["trees"]:
                for leaf,i,threshold,l,r,value in tree:
                    if not leaf:self.assertTrue(0<=i<len(m["features"]) and 0<=l<len(tree) and 0<=r<len(tree))
            q=probability(m,[0.]*len(m["features"]));self.assertTrue(0<=q<=1)
if __name__=="__main__":unittest.main()
