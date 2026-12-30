"""Causal reserve/backoff and budget negative controls."""
import copy,unittest
from reserve_sim import episode,COHORTS
from reserve_policy import Reserve,run
from schedule import Fixed,select_indices
from test_temporal import f
from temporal import validate_frame
from infer import verify_episode
def scout(t,score=.1,cut=False):return {"pts":t,"change_score":score,"cut_hint":cut,"quality_hint":"clear"}
def missing(t):
    x=f(t,visible=False);x["fields"]["gold"]={"visibility":"visible","candidates":[],"evidence":None};return x
class Tests(unittest.TestCase):
 def test_base_reserve_regular_when_no_triggers(self):
    p=Reserve(use_scout=False,use_feedback=False,idle=10.)
    s=[scout(100+i*100) for i in range(20)];idx,_=select_indices(s,lambda i:f(s[i]["pts"]),p)
    self.assertEqual(idx,[0,4,8,12,16]);self.assertEqual(p.base_count,5);self.assertEqual(p.extra_count,0)
 def test_independent_midpoints_and_min_spacing(self):
    p=Reserve(threshold=.5);s=[scout(100+i*100,.99) for i in range(30)]
    ix,rs=select_indices(s,lambda i:f(s[i]["pts"]),p)
    self.assertTrue(all(b-a>=2 for a,b in zip(ix,ix[1:])))
    self.assertTrue(all(i%4 in (0,2) for i in ix));self.assertGreater(p.extra_count,0);self.assertTrue(all(i%4==0 for i,r in zip(ix,rs) if r=="reserved_base"))
 def test_credit_bound_with_discontinuities(self):
    s=[scout(t,.99) for t in (100,600,1100,1600,1700,2500,3300,3500,5000,8000)]
    p=Reserve(threshold=.5);ix,_=select_indices(s,lambda i:f(s[i]["pts"]),p)
    self.assertLessEqual(len(ix),1+.45*len(s));self.assertGreaterEqual(p.min_credit,-1e-8);self.assertGreater(p.base_credit_blocks,0)
 def test_backoff_suppresses_extras_but_not_base(self):
    p=Reserve(threshold=.5,backoff=.35);s=[scout(100+i*100,.99) for i in range(15)]
    ix,rs=select_indices(s,lambda i:missing(s[i]["pts"]),p)
    self.assertGreater(p.backoff_blocks,0);self.assertGreaterEqual(p.base_count,3)
 def test_no_scout_control_invariant_to_scout_values(self):
    a=Reserve(use_scout=False,use_feedback=False,idle=1.2);b=Reserve(use_scout=False,use_feedback=False,idle=1.2)
    s=[scout(100+i*100,.01) for i in range(50)];r=[scout(x["pts"],.99,True) for x in s]
    x,_=select_indices(s,lambda i:f(s[i]["pts"]),a);y,_=select_indices(r,lambda i:f(r[i]["pts"]),b);self.assertEqual(x,y)
 def test_only_selected_recognition_callback(self):
    e=episode("dev_mixed",0,steps=60);p=Reserve();calls=[]
    def read(i):calls.append(i);return e["frames"][i]
    ix,_=select_indices(e["scout"],read,p);self.assertEqual(ix,calls)
 def test_unselected_mutation_no_lookahead(self):
    e=episode("dev_mixed",1,steps=60);r=run(e,Reserve());selected=set(r["indices"])
    x=dict(e,frames=[a if i in selected else None for i,a in enumerate(e["frames"])]);x["frames"][0]=e["frames"][0];x["frames"][-1]=e["frames"][-1]
    self.assertEqual(run(x,Reserve())["indices"],r["indices"])
 def test_no_gold_required(self):
    e=episode("dev_outage",0,steps=60);self.assertEqual(run(e,Reserve()),run({"frames":e["frames"],"scout":e["scout"]},Reserve()))
 def test_prefix_invariance(self):
    e=episode("dev_mixed",2,steps=40);a,b=Reserve(),Reserve()
    for i,s in enumerate(e["scout"][:20]):
        x=a.choose(s);y=b.choose(copy.deepcopy(s));self.assertEqual(x,y)
        if x:a.feedback(e["frames"][i]);b.feedback(e["frames"][i])
    for i in range(20,40):
        s=e["scout"][i];z=dict(s,change_score=1-s["change_score"])
        if a.choose(s):a.feedback(e["frames"][i])
        if b.choose(z):b.feedback(e["frames"][i])
 def test_fresh_outage_packet_digest_and_visibility(self):
    e=episode("reserve_novel_outage",0,steps=100);verify_episode({k:e[k] for k in ("episode_id","source_sha256","frames","dataset_class")})
    for fr in e["frames"]:validate_frame(fr)
    self.assertGreater(sum(o["visibility"]=="visible" and not o["candidates"] and g[f]["eligible"] for fr,g in zip(e["frames"],e["gold"]) for f,o in fr["fields"].items()),0)
 def test_disjoint_family_ranges(self):
    a=set()
    for n,base,off in COHORTS.values():
        for i in range(n):
            k=(base,i+off);self.assertNotIn(k,a);self.assertGreater(off,900);a.add(k)
if __name__=="__main__":unittest.main()
