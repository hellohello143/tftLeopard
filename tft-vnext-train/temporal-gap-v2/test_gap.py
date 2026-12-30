"""Synthetic negative controls and gap-specific invariant tests."""
import copy,json,unittest
from pathlib import Path
from gap_model import GapFeatureStream,GapObserver,GAP_FEATURES,BASE_FEATURES,TIME_FEATURES,RICH_FEATURES
from gap_simulate import augmented_episode,NEW,BASE
from simulate import FIELDS
from temporal import EventProposer,Observer,validate_frame
from infer import verify_episode
from test_temporal import f,RULE
from train_gap import batch_probability,predict,fill_scores,extract

def missing(t,**kw):
    x=f(t,visible=False,**kw);x["fields"]["gold"]={"visibility":"visible","candidates":[],"evidence":None};return x
def parents(rows):return rows["gold"][0]["parents"]
def policy():
    return {field:{"threshold":.90,"margin":0.} for field in FIELDS}
class GapTests(unittest.TestCase):
    def test_short_visible_gap_no_output_and_history_reappears(self):
        s=GapFeatureStream();s.transform(f(100));a,_=s.transform(missing(400));self.assertEqual(a["gold"],[])
        a,_=s.transform(f(700,"2"));self.assertEqual({x["pts"] for x in parents(a)},{100,700})
        self.assertEqual(len(a["gold"][0]["x"]),len(BASE_FEATURES+TIME_FEATURES+RICH_FEATURES+GAP_FEATURES))
        self.assertEqual(a["gold"][0]["x"][-len(GAP_FEATURES)+5],1.)
    def test_long_gap_forgets_history(self):
        s=GapFeatureStream();s.transform(f(100));s.transform(missing(700));s.transform(missing(1300));a,_=s.transform(f(1900,"2"))
        self.assertEqual([x["pts"] for x in parents(a)],[1900])
    def test_hidden_clears_not_bridge(self):
        s=GapFeatureStream();s.transform(f(100));s.transform(f(400,visible=False));a,_=s.transform(f(700,"2"))
        self.assertEqual([x["pts"] for x in parents(a)],[700])
    def test_cut_clears_gap(self):
        s=GapFeatureStream();s.transform(f(100));s.transform(missing(400));a,r=s.transform(f(700,"2",cut=True));self.assertTrue(r)
        self.assertEqual([x["pts"] for x in parents(a)],[700])
    def test_phase_clears_gap(self):
        s=GapFeatureStream();s.transform(f(100));s.transform(missing(400));a,r=s.transform(f(700,"2",phase="combat"));self.assertTrue(r)
        self.assertEqual([x["pts"] for x in parents(a)],[700])
    def test_view_clears_gap(self):
        s=GapFeatureStream();s.transform(f(100));s.transform(missing(400,role="scout"));a,r=s.transform(f(700,"2"));self.assertTrue(r)
        self.assertEqual([x["pts"] for x in parents(a)],[700])
    def test_timestamp_gap(self):
        s=GapFeatureStream();s.transform(f(100));s.transform(missing(400));a,r=s.transform(f(2500,"2"));self.assertTrue(r);self.assertEqual([x["pts"] for x in parents(a)],[2500])
    def test_scope_unknown_patch_even_visible(self):
        s=GapFeatureStream();a,r=s.transform(f(100,patch="toy-unseen"));self.assertTrue(r);self.assertEqual(a["gold"],[])
    def test_resume_never_injects_old_value(self):
        s=GapFeatureStream();s.transform(f(100,"1"));s.transform(missing(400));a,_=s.transform(f(700,"2"));self.assertEqual([r["candidate"] for r in a["gold"]],["2"])
    def test_duplicate_not_double_vote_after_visible_gap(self):
        s=GapFeatureStream();s.transform(f(100,unique=8));s.transform(missing(400));a,_=s.transform(f(700,unique=8))
        self.assertEqual(len(a["gold"][0]["parents"]),1)
    def test_prefix_invariance(self):
        model=dict(RULE,mode="causal_gap_aware");a=GapObserver(model,policy());b=GapObserver(model,policy())
        seq=[f(100),missing(400),f(700,"2")]
        for x in seq:self.assertEqual(a.step(x),b.step(copy.deepcopy(x)))
        a.step(f(1000,"3"));b.step(f(1000,"90"))
    def test_direct_feature_prefix_equality(self):
        a,b=GapFeatureStream(),GapFeatureStream();prefix=[f(100),missing(400),f(700,"2")]
        for frame in prefix:self.assertEqual(a.transform(frame),b.transform(copy.deepcopy(frame)))
        a.transform(f(1000,"3"));b.transform(f(1000,"90"))
    def test_visible_no_candidate_explicit_reason(self):
        ob=GapObserver(dict(RULE,mode="causal_gap_aware"),policy())
        ob.step(f(100));x,_=ob.step(missing(400));self.assertEqual(x["gold"]["reason"],"visible_ocr_no_candidate");self.assertFalse(x["gold"]["gap_recovery"]["value_carried"])
        x,_=ob.step(f(700,"2"));self.assertTrue(x["gold"]["gap_recovery"]["short_history_retained"])
    def test_no_event_across_missing(self):
        ob=GapObserver(dict(RULE,mode="causal_gap_aware"),policy());ep=EventProposer();out=[]
        for frame in [f(100),f(300),missing(500),f(700,"2"),f(900,"2")]:
            obs,reset=ob.step(frame);out.extend(ep.step(frame,obs,reset))
            if frame["pts"]==500:self.assertEqual(obs["gold"]["status"],"abstain")
        self.assertEqual(out,[])
    def test_generator_deterministic_and_valid(self):
        for split in NEW:
            a=augmented_episode(split,0);b=augmented_episode(split,0);self.assertEqual(a["source_sha256"],b["source_sha256"])
            verify_episode({k:a[k] for k in ("episode_id","source_sha256","frames","dataset_class")})
            for fr in a["frames"]:validate_frame(fr)
    def test_generator_ocr_missing_vs_hidden_gold(self):
        e=augmented_episode("gap_hard_test",0);missing_count=hidden_count=0
        for frame,gold in zip(e["frames"],e["gold"]):
            for field,o in frame["fields"].items():
                if o["visibility"]=="visible" and not o["candidates"] and frame["patch_scope"]=="toy-known" and frame["view_role"]=="own":
                    missing_count+=1;self.assertTrue(gold[field]["eligible"])
                if o["visibility"] in ("occluded","foreign_or_unknown","hidden"):
                    hidden_count+=1;self.assertFalse(gold[field]["eligible"])
        self.assertGreater(missing_count,0);self.assertGreater(hidden_count,0)
    def test_new_base_episode_ranges_disjoint(self):
        ids=set()
        for val in NEW.values():
            for i in range(val["n"]):
                k=(val["base"],val["offset"]+i);self.assertNotIn(k,ids);ids.add(k);self.assertGreater(k[1],500)
    def test_batch_matches_previous_observer(self):
        card=json.loads((BASE/"rich-results/model.json").read_text());model=card["models"]["rich_gbm_causal_strict"];p=card["policies"]["rich_gbm_causal_strict"]
        e=augmented_episode("gap_mixed_train",0,steps=15);fr=extract(e,("causal_rich",))
        bat=fill_scores(fr,{"m":model})["m"];ob=Observer(model,{f:p[f]["threshold"] for f in FIELDS},{f:p[f]["margin"] for f in FIELDS})
        for i,(frame,_,_) in enumerate(fr):
            old,_=ob.step(frame);new=predict(frame,bat[i],p);self.assertEqual(old,new)
    def test_invalid_roi_packet_refused(self):
        fr=f(100);fr["fields"]["gold"]["evidence"]["signal_sha256"]="f"*64
        with self.assertRaises(ValueError):GapFeatureStream().transform(fr)
if __name__=="__main__":unittest.main()
