"""Causal scheduling and actual-present source evidence invariants."""
import copy,json,unittest
from pathlib import Path
from dense_simulate import episode
from schedule import Fixed,Adaptive,select_indices,run_schedule,sampled_episode,sensor_supported
from benchmark_sampling import SpacingGuard,evaluate_schedule
from infer import verify_episode
from temporal import validate_frame,Observer
from test_temporal import f,RULE

def scout(t,score=.15,cut=False):return {"pts":t,"change_score":score,"cut_hint":cut,"quality_hint":"clear"}
class SamplingTests(unittest.TestCase):
 def test_fixed_exact_regular_cadences(self):
    sc=[scout(100+i*100) for i in range(20)]
    for fps,expected in ((2,list(range(0,20,5))),(5,list(range(0,20,2))),(10,list(range(20)))):
        ix,_=select_indices(sc,lambda i:f(sc[i]["pts"]),Fixed(fps));self.assertEqual(ix,expected)
 def test_fixed_actual_pts_gap_no_interpolation(self):
    sc=[scout(t) for t in (100,200,1000,1100,2000)]
    ix,_=select_indices(sc,lambda i:f(sc[i]["pts"]),Fixed(5));self.assertEqual(ix,[0,2,4])
 def test_adaptive_expensive_callback_only_selected(self):
    e=episode("dev",0,steps=60);calls=[]
    def recognize(i):calls.append(i);return e["frames"][i]
    ix,_=select_indices(e["scout"],recognize,Adaptive(3.5,.6));self.assertEqual(ix,calls)
 def test_unselected_packet_mutation_cannot_affect_decisions(self):
    e=episode("dev",1,steps=60);r=run_schedule(e,Adaptive(5,.6));selected=set(r["indices"]);e2=dict(e,frames=[x if i in selected else None for i,x in enumerate(e["frames"])])
    # preserve actual boundary PTS for duration calculation only
    e2["frames"][0]=e["frames"][0];e2["frames"][-1]=e["frames"][-1]
    self.assertEqual(r["indices"],run_schedule(e2,Adaptive(5,.6))["indices"])
 def test_schedule_does_not_need_gold(self):
    e=episode("dev",2,steps=50);r=run_schedule(e,Adaptive(3.5,.6));x={"frames":e["frames"],"scout":e["scout"]}
    self.assertEqual(r,run_schedule(x,Adaptive(3.5,.6)))
 def test_prefix_invariance(self):
    e=episode("dev",3,steps=50);a=Adaptive(5,.6);b=Adaptive(5,.6)
    for i,s in enumerate(e["scout"][:25]):
        aa=a.choose(s);bb=b.choose(copy.deepcopy(s));self.assertEqual(aa,bb)
        if aa:a.feedback(e["frames"][i]);b.feedback(e["frames"][i])
    for i in range(25,50):
        s=e["scout"][i];s2=dict(s,change_score=1-s["change_score"])
        if a.choose(s):a.feedback(e["frames"][i])
        if b.choose(s2):b.feedback(e["frames"][i])
 def test_token_cost_constrained(self):
    e=episode("dev",4)
    for b in (3.5,5.0):
        r=run_schedule(e,Adaptive(b,.5));self.assertLessEqual(r["cost_units"],b*r["source_seconds"]+3.01)
 def test_sample_subset_preserves_source_ptses(self):
    e=episode("dev",5,steps=40);r=run_schedule(e,Fixed(2));s=sampled_episode(e,r["indices"])
    self.assertEqual(s["source_sha256"],e["source_sha256"])
    self.assertEqual([x["pts"] for x in s["frames"]],[e["frames"][i]["pts"] for i in r["indices"]])
    self.assertEqual(len(s["frames"]),len(r["indices"]))
 def test_full_dense_source_valid_and_scout_value_free(self):
    for split in ("dev","mixed","novel_shift"):
        e=episode(split,0,steps=32);verify_episode({k:e[k] for k in ("episode_id","source_sha256","frames","dataset_class")})
        for fr,s in zip(e["frames"],e["scout"]):validate_frame(fr);self.assertEqual(set(s),{"pts","change_score","cut_hint","quality_hint"});self.assertEqual(fr["pts"],s["pts"])
 def test_spacing_guard_does_not_use_close_packets(self):
    b=Observer(RULE,.9);g=SpacingGuard()
    for t,status in ((100,"candidate"),(200,"abstain"),(300,"candidate")):
        frame=f(t);o,r=b.step(frame);v=g.apply(frame,o,r);self.assertEqual(v["gold"]["status"],status)
 def test_spacing_guard_reset(self):
    b=Observer(RULE,.9);g=SpacingGuard()
    for t,cut in ((100,False),(200,True)):
        frame=f(t,cut=cut);o,r=b.step(frame);self.assertEqual(g.apply(frame,o,r)["gold"]["status"],"candidate")
 def test_sensor_supported_distinct_spacing(self):
    frames=[f(100,"1"),f(300,"1"),f(500,"2"),f(700,"2")];g=[{k:{"eligible":True} for k in z["fields"]} for z in frames]
    e={"frames":frames,"gold":g,"events":[{"field":"gold","old":"1","new":"2","pts":500,"shot_id":"span1","subject":"ownerA"}]}
    support,lat=sensor_supported(e,[0,1,2,3]);self.assertEqual(support,{0});self.assertEqual(lat,[0])
    frames[3]=f(700,"2",unique=500);self.assertEqual(sensor_supported(e,[0,1,2,3])[0],set())
 def test_frozen_model_schedule_typed_only(self):
    root=Path(__file__).resolve().parents[1];b=json.loads((root/"temporal-gap-v2/results/model.json").read_text());fc=json.loads((root/"temporal-chain-v3/results/field-model.json").read_text());ec=json.loads((root/"temporal-chain-v3/results/event-model.json").read_text())
    e=episode("dev",0,steps=40);r=run_schedule(e,Fixed(5));s=sampled_episode(e,r["indices"])
    fields,events=evaluate_schedule(s,b["models"][fc["base_model_name"]],fc,ec)
    for c in fields.values():self.assertEqual(c["unsafe_accepted"],0);self.assertEqual(c["unsafe_missing"],0)
    self.assertEqual(events["verified_policy"],[])
if __name__=="__main__":unittest.main()
