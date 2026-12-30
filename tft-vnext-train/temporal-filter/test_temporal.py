"""Negative controls for a synthetic, causal sensor consumer; not accuracy tests."""
import copy,json,unittest
from pathlib import Path
from simulate import digest,episode,FIELDS,ROIS
from temporal import Observer,FeatureStream,EventProposer,BASE_FEATURES,TIME_FEATURES,validate_frame
from train_benchmark import match_events
from infer import verify_episode,infer
HASH="a"*64
# Untrained deterministic rule for fixtures. Classifier tests run separately using
# trained weights. High-score top candidates only to isolate timing semantics.
RULE={"mode":"independent","score_type":"raw"}
def f(pts,value="1",unique=None,role="own",shot="span1",visible=True,phase="planning",cut=False,cue=None,patch="toy-known",score=.99):
    frame=dict(episode_id="synthetic-fixture",source_sha256=HASH,source_class="synthetic_observation",grant_scope="generated_original_local_training",
               pts=pts,time_base=[1,1000],shot_id=shot,cut=cut,view_role=role,view_subject="ownerA" if role=="own" else "foreignB",
               hud_subject="ownerA" if role=="own" else None,phase=phase,quality="clear",patch_scope=patch,fields={},cues=[])
    for field in FIELDS:frame["fields"][field]={"visibility":"hidden","candidates":[],"evidence":None}
    if visible:
        cs=[{"value":value,"score":score}]
        sig={"synthetic_only":True,"episode":frame["episode_id"],"serial":pts if unique is None else unique,
             "field":"gold","bbox_xyxy_px":ROIS["gold"],"candidate_packet":cs}
        frame["fields"]["gold"]={"visibility":"visible","candidates":cs,"evidence":{"bbox_xyxy_px":ROIS["gold"],"signal":sig,"signal_sha256":digest(sig)}}
    if cue:
        for idx,(action,s) in enumerate(cue):
            c={"field":"gold","action":action,"actor":"ownerA","score":s,"pts":pts,"signal_type":"synthetic_action_cue","cue_id":f"cue:{pts}:{idx}"}
            c["cue_sha256"]=digest(c);frame["cues"].append(c)
    return frame
def run(frames,model=RULE):
    ob=Observer(model,.90,0.);ep=EventProposer();out=[];ev=[]
    for frame in frames:
        o,reset=ob.step(frame);out.append(o);ev.extend(ep.step(frame,o,reset))
    return out,ev
def known_change(cue=None):
    return [f(100,cut=True),f(300),f(500,"2",cue=cue),f(700,"2")]
class NegativeControls(unittest.TestCase):
    def test_prefix_invariance(self):
        frames=known_change()+[f(900,"3")]
        a=run(frames)
        b=run(frames[:-1]+[f(900,"90")])
        self.assertEqual(a[0][:-1],b[0][:-1]);self.assertEqual(a[1],b[1])
    def test_hidden_and_unknown_not_empty(self):
        out,ev=run([f(100),f(300),f(500,visible=False),f(700,"2"),f(900,"2")])
        self.assertEqual(out[2]["gold"]["status"],"abstain");self.assertIsNone(out[2]["gold"]["value"]);self.assertEqual(ev,[])
    def test_wrong_view(self):
        out,ev=run([f(100),f(300),f(500,"2",role="scout"),f(700,"2"),f(900,"2")])
        self.assertIsNone(out[2]["gold"]["value"]);self.assertEqual(ev,[])
    def test_unknown_patch(self):
        out,_=run([f(100,patch="future-id")]);self.assertIsNone(out[0]["gold"]["value"])
    def test_replay(self):
        out,ev=run([f(100),f(300),f(500,"2",role="replay"),f(700,"2"),f(900,"2")])
        self.assertIsNone(out[2]["gold"]["value"]);self.assertEqual(ev,[])
    def test_cut(self):
        self.assertEqual(run([f(100),f(300),f(500,"2",cut=True),f(700,"2")])[1],[])
    def test_shot(self):
        self.assertEqual(run([f(100),f(300),f(500,"2",shot="span2"),f(700,"2",shot="span2")])[1],[])
    def test_gap(self):
        self.assertEqual(run([f(100),f(300),f(2800,"2"),f(3050,"2")])[1],[])
    def test_phase(self):
        self.assertEqual(run([f(100),f(300),f(500,"2",phase="combat"),f(700,"2",phase="combat")])[1],[])
    def test_duplicate_independent(self):
        _,ev=run([f(100),f(300),f(500,"2",unique=9),f(700,"2",unique=9)])
        self.assertEqual(ev,[])
    def test_duplicate_no_history_weight(self):
        s=FeatureStream("causal");s.transform(f(100,unique=9));a,_=s.transform(f(300,unique=9))
        self.assertEqual(a["gold"][0]["x"][-2:], [0.,1.]);self.assertEqual(len(a["gold"][0]["parents"]),1)
        b,_=s.transform(f(500,unique=10));self.assertEqual(b["gold"][0]["x"][-2:], [1.,0.])
    def test_duplicate_across_history_expiry(self):
        s=FeatureStream("causal")
        for pts in (100,1000,1900,2800):
            a,_=s.transform(f(pts,unique=9))
        self.assertEqual(a["gold"][0]["x"][-2:], [0.,1.])
    def test_no_cause_from_delta(self):
        _,ev=run(known_change());self.assertEqual(len(ev),1);e=ev[0]
        self.assertEqual((e["lower_pts"],e["upper_pts"],e["available_pts"]),(300,500,700))
        self.assertIsNone(e["action_hypothesis"]);self.assertFalse(e["action_confirmed"])
    def test_explicit_cue_remains_hypothesis(self):
        _,ev=run(known_change([("income",.99)]))
        self.assertEqual(ev[0]["action_hypothesis"],"income");self.assertFalse(ev[0]["action_confirmed"])
        self.assertEqual(ev[0]["cue_evidence"][0]["pts"],500)
    def test_conflicting_cue(self):
        _,ev=run(known_change([("income",.99),("sale",.93)]));self.assertIsNone(ev[0]["action_hypothesis"])
    def test_cue_below_gate(self):
        _,ev=run(known_change([("income",.80)]));self.assertIsNone(ev[0]["action_hypothesis"])
    def test_bad_digest(self):
        x=f(100);x["fields"]["gold"]["evidence"]["signal_sha256"]="b"*64
        with self.assertRaises(ValueError):run([x])
    def test_bad_candidate_swap(self):
        x=f(100);x["fields"]["gold"]["candidates"]=[{"value":"4","score":.99}]
        with self.assertRaises(ValueError):run([x])
    def test_cue_swap(self):
        x=f(100,cue=[("income",.99)]);x["cues"][0]["action"]="buy"
        with self.assertRaises(ValueError):run([x])
    def test_source_rights(self):
        x=f(100);x["grant_scope"]="local_read_only"
        with self.assertRaises(ValueError):run([x])
    def test_nonmonotonic(self):
        with self.assertRaises(ValueError):run([f(300),f(300)])
    def test_candidate_injected_future_ref(self):
        x=f(100);o,_=Observer(RULE,.9).step(x)
        future=copy.deepcopy(o["gold"]["evidence"][0]);future["pts"]=800;o["gold"]["evidence"].append(future)
        with self.assertRaises(ValueError):EventProposer().step(x,o)
    def test_candidate_unsupported_value(self):
        x=f(100);o,_=Observer(RULE,.9).step(x);o["gold"]["value"]="4"
        with self.assertRaises(ValueError):EventProposer().step(x,o)
    def test_event_matching_no_duplicate_credit(self):
        _,ev=run(known_change());g=[{"field":"gold","old":"1","new":"2","shot_id":"span1","subject":"ownerA","pts":500}]
        self.assertEqual(len(match_events(ev+ev,g)),1)
    def test_label_free_file_digest(self):
        e=episode("train",0,steps=9);x={k:e[k] for k in ("episode_id","source_sha256","frames","dataset_class")}
        verify_episode(x);x["frames"][0]["phase"]="combat"
        with self.assertRaises(ValueError):verify_episode(x)
    def test_infer_never_reads_gold(self):
        e=episode("train",0,steps=9);card={"models":{"trained_causal":RULE},"policies":{"trained_causal":{f:{"threshold":.9,"margin":0.} for f in FIELDS}}}
        x={k:e[k] for k in ("episode_id","source_sha256","frames","dataset_class")}
        self.assertEqual(len(list(infer(x,card))),9)
        with self.assertRaises(ValueError):list(infer(e,card))
if __name__=="__main__":unittest.main()
