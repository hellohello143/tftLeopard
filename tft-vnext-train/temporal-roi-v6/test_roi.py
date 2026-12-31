"""Per-ROI causal budget and source evidence invariants."""
import copy,json,unittest
from pathlib import Path
from roi_sim import episode,verify,ROIS,GROUP,digest,BOX
from roi_schedule import run_schedule,metadata,Budget,COST
from roi_model import Stream,Intervals,predict
from train_roi import matches,sensor_support
def frame(t,value="10",token=None,hidden=False,cut=False):
    f=episode("train",123,steps=1)["frames"][0]
    f["pts"]=t;f["cut"]=cut;f["shot_id"]="span1";f["view_role"]="own";f["patch"]="toy-known";f["phase"]="planning";f["quality"]="clear"
    for r in ROIS:f["visibility"][r]="hidden";f["packets"][r]={"candidates":[],"evidence":None}
    r="gold";f["visibility"][r]="hidden" if hidden else "visible"
    cs=[{"value":value,"score":.99}];sig={"synthetic_only":True,"episode":f["episode_id"],"serial":t if token is None else token,"roi":r,"bbox_xyxy_px":BOX[r],"candidate_packet":cs}
    p={"candidates":cs,"evidence":{"signal":sig,"signal_sha256":digest(sig),"bbox_xyxy_px":BOX[r]}}
    if not hidden:f["packets"][r]=p
    f["source_sha256"]="a"*64;return f
def fake_scores(fs):
    return {r:[(.99,x) for x in rr] for r,rr in fs.items()}
P={g:{"threshold":.5,"margin":0.} for g in set(GROUP.values())}
class Tests(unittest.TestCase):
 def test_cost_profile(self):self.assertTrue(all(v>0 for v in COST.values()))
 def test_fixed_budget_causal(self):
    e=episode("train",0,steps=95)
    for name in ("fixed5","static_field_rates","adaptive_priority"):
        rows,r=run_schedule(e,name);spend=dep=0.
        for row in rows:
            dep+=row["budget_deposit"];spend+=sum(COST[x] for x in row["selected"])
            self.assertLessEqual(spend,dep+1e-6);self.assertEqual(set(row["observed"]),set(row["selected"]))
        self.assertLessEqual(r["measured_proxy_ms"],r["fixed5_budget_ms"]+1e-6)
 def test_unselected_roi_mutation_does_not_change_schedule(self):
    e=episode("train",1,steps=60);rows,m=run_schedule(e,"adaptive_priority")
    x=copy.deepcopy(e)
    for f,row in zip(x["frames"],rows):
        for r in ROIS:
            if r not in row["selected"]:f["packets"][r]=None
    other,_=run_schedule(x,"adaptive_priority")
    self.assertEqual([a["selected"] for a in rows],[a["selected"] for a in other])
 def test_schedule_does_not_need_gold(self):
    e=episode("train",2,steps=40);x={"frames":e["frames"]}
    a,_=run_schedule(e,"adaptive_priority");b,_=run_schedule(x,"adaptive_priority");self.assertEqual(a,b)
 def test_generator_scope_and_source_digest(self):
    for s in ("train","calibration","mixed_test","novel_field_dropout"):
        e=episode(s,0,steps=20);verify(e)
        verify({k:e[k] for k in ("episode_id","source_sha256","frames","scope")},True)
 def test_unsampled_no_value_or_output(self):
    s=Stream();a=frame(100);o,_=s.step(metadata(a),{"gold":a["packets"]["gold"]});self.assertIn("gold",o)
    o,_=s.step(metadata(frame(200)),{});self.assertNotIn("gold",o)
 def test_hidden_clears_history_even_unsampled(self):
    s=Stream();a=frame(100);s.step(metadata(a),{"gold":a["packets"]["gold"]});s.step(metadata(frame(200,hidden=True)),{})
    a=frame(300);o,_=s.step(metadata(a),{"gold":a["packets"]["gold"]});self.assertEqual([e["pts"] for e in o["gold"][0]["evidence"]],[300])
 def test_duplicate_no_double_history(self):
    s=Stream();a=frame(100,token=9);s.step(metadata(a),{"gold":a["packets"]["gold"]})
    a=frame(300,token=9);o,_=s.step(metadata(a),{"gold":a["packets"]["gold"]});self.assertEqual(len(o["gold"][0]["evidence"]),1)
 def test_roi_hash_mismatch_rejects(self):
    s=Stream();a=frame(100);a["packets"]["gold"]["evidence"]["signal_sha256"]="f"*64
    with self.assertRaises(ValueError):s.step(metadata(a),{"gold":a["packets"]["gold"]})
 def test_public_bbox_cannot_relocate_evidence(self):
    a=frame(100);a["packets"]["gold"]["evidence"]["bbox_xyxy_px"]=[0,0,96,96]
    with self.assertRaises(ValueError):Stream().step(metadata(a),{"gold":a["packets"]["gold"]})
 def test_rehashed_wrong_bbox_rejected(self):
    a=frame(100);ev=a["packets"]["gold"]["evidence"];ev["signal"]["bbox_xyxy_px"]=[0,0,96,96]
    ev["bbox_xyxy_px"]=[0,0,96,96];ev["signal_sha256"]=digest(ev["signal"])
    with self.assertRaises(ValueError):Stream().step(metadata(a),{"gold":a["packets"]["gold"]})
 def test_future_packet_rejected_even_with_rehashed_episode(self):
    e=episode("train",0,steps=10)
    f=next(f for f in e["frames"] if any(p["candidates"] for p in f["packets"].values()))
    p=next(p for p in f["packets"].values() if p["candidates"]);ev=p["evidence"]
    ev["signal"]["serial"]=len(e["frames"])+1;ev["signal_sha256"]=digest(ev["signal"])
    bare=[{k:v for k,v in f.items() if k not in ("source_sha256","scope")} for f in e["frames"]]
    e["source_sha256"]=digest(bare)
    for f in e["frames"]:f["source_sha256"]=e["source_sha256"]
    with self.assertRaises(ValueError):verify(e)
 def test_unknown_policy_and_clock_rejected(self):
    with self.assertRaises(ValueError):run_schedule({"frames":[]},"typo")
    a=frame(100);m=metadata(a);m["time_base"]=[1,30]
    with self.assertRaises(ValueError):Stream().step(m,{})
    with self.assertRaises(ValueError):Stream().step(metadata(a),{"typo":{}})
 def test_intervals_two_independent_spaced(self):
    s=Stream();ep=Intervals();out=[]
    for t,v in ((100,"10"),(300,"10"),(500,"20"),(700,"20")):
        a=frame(t,v);m=metadata(a);p={"gold":a["packets"]["gold"]};fs,reset=s.step(m,p);out+=ep.step(m,p,predict(m,fake_scores(fs),P),reset)
    self.assertEqual(len(out),1);self.assertEqual((out[0]["lower_pts"],out[0]["upper_pts"],out[0]["available_pts"]),(300,500,700));self.assertFalse(out[0]["event_confirmed"]);self.assertFalse(out[0]["continuous_visibility_claim"])
 def test_unsampled_hidden_breaks_interval(self):
    s=Stream();ep=Intervals();out=[]
    for t,v,hide in ((100,"10",False),(300,"10",False),(400,"10",True),(500,"20",False),(700,"20",False)):
        a=frame(t,v,hidden=hide);m=metadata(a);p={} if hide else {"gold":a["packets"]["gold"]};fs,reset=s.step(m,p);out+=ep.step(m,p,predict(m,fake_scores(fs),P),reset)
    self.assertEqual(out,[])
 def test_no_forward_values_on_visible_missing(self):
    s=Stream();a=frame(100);s.step(metadata(a),{"gold":a["packets"]["gold"]});b=frame(300);p={"gold":{"candidates":[],"evidence":None}}
    fs,_=s.step(metadata(b),p);o=predict(metadata(b),fake_scores(fs),P);self.assertIsNone(o["gold"]["value"])
 def test_prefix_feature_invariance(self):
    a,b=Stream(),Stream()
    for x in (frame(100),frame(300),frame(500,"20")):
        self.assertEqual(a.step(metadata(x),{"gold":x["packets"]["gold"]}),b.step(metadata(copy.deepcopy(x)),{"gold":copy.deepcopy(x["packets"]["gold"])}))
    x=frame(700,"30");y=frame(700,"99");a.step(metadata(x),{"gold":x["packets"]["gold"]});b.step(metadata(y),{"gold":y["packets"]["gold"]})
if __name__=="__main__":unittest.main()
