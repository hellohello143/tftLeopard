"""Independent generated chain/event structural negative controls."""
import copy,json,unittest
from pathlib import Path
from chain_model import ChainStream,ChainEventProposer,predict,CHAIN_FEATURES,chain_episode
from gap_model import GapFeatureStream
from chain_simulate import episode,COHORTS
from simulate import FIELDS,ROIS,digest
from temporal import validate_frame
from infer import verify_episode
from test_temporal import f as base_f
from train_chain import sensor_eligible
def item_frame(t,value="bench:sword",token=None,visible=True,missing=False,**kw):
    fr=base_f(t,visible=False,**kw)
    if visible:
        cs=[{"value":value,"score":.99}]
        sig={"synthetic_only":True,"episode":fr["episode_id"],"serial":t if token is None else token,"field":"item","bbox_xyxy_px":ROIS["item"],"candidate_packet":cs}
        fr["fields"]["item"]={"visibility":"visible","candidates":cs,"evidence":{"bbox_xyxy_px":ROIS["item"],"signal":sig,"signal_sha256":digest(sig)}}
    if missing:fr["fields"]["item"]={"visibility":"visible","candidates":[],"evidence":None}
    return fr
def policy(t=.45):
    return {f:{"threshold":t,"margin":0.} for f in FIELDS}
class Runner:
    def __init__(self):
        self.base=GapFeatureStream();self.chain=ChainStream()
    def step(self,fr,item_gate=True):
        b,r=self.base.transform(fr);rank={f:[(.99,x) for x in rr] for f,rr in b.items()};c,rr=self.chain.transform(fr,rank,r)
        ranked={f:[(.99,x) for x in cs] for f,cs in c.items()}
        return predict(fr,ranked,policy(),item_gate),rr,c

class Tests(unittest.TestCase):
 def test_first_item_abstains_second_distinct_visible_support(self):
    a=Runner();o,_,_=a.step(item_frame(100));self.assertEqual(o["item"]["status"],"abstain")
    o,_,_=a.step(item_frame(300));self.assertEqual(o["item"]["status"],"candidate");self.assertGreaterEqual(o["item"]["chain_support_count"],2);self.assertFalse(o["item"]["state_confirmed"])
 def test_exact_duplicate_never_two_packets(self):
    a=Runner();a.step(item_frame(100,token=7));o,_,_=a.step(item_frame(300,token=7));self.assertEqual(o["item"]["status"],"abstain");self.assertEqual(o["item"]["chain_support_count"],1)
 def test_visible_gap_breaks_current_confirmation(self):
    a=Runner();a.step(item_frame(100));a.step(item_frame(300));o,_,_=a.step(item_frame(500,missing=True));self.assertIsNone(o["item"]["value"])
    o,_,_=a.step(item_frame(700));self.assertEqual(o["item"]["status"],"abstain");self.assertEqual(o["item"]["chain_support_count"],1)
    o,_,_=a.step(item_frame(900));self.assertEqual(o["item"]["status"],"candidate")
 def test_hidden_breaks(self):
    a=Runner();a.step(item_frame(100));a.step(item_frame(300));a.step(item_frame(500,visible=False));o,_,_=a.step(item_frame(700));self.assertEqual(o["item"]["status"],"abstain")
 def test_cut_breaks(self):
    a=Runner();a.step(item_frame(100));a.step(item_frame(300));o,r,_=a.step(item_frame(500,cut=True));self.assertTrue(r);self.assertEqual(o["item"]["status"],"abstain")
 def test_unknown_patch_blocks_current_candidate(self):
    a=Runner();o,_,_=a.step(item_frame(100,patch="toy-unseen"),False);self.assertIsNone(o["item"]["value"])
 def test_value_never_inserted_from_old(self):
    a=Runner();a.step(item_frame(100,"bench:sword"));o,_,c=a.step(item_frame(300,"bench:bow"),False);self.assertEqual([r["candidate"] for r in c["item"]],["bench:bow"]);self.assertEqual(o["item"]["value"],"bench:bow")
 def test_prefix_invariance(self):
    a,b=Runner(),Runner()
    for fr in [item_frame(100),item_frame(300),item_frame(500,missing=True),item_frame(700)]:
        self.assertEqual(a.step(fr),b.step(copy.deepcopy(fr)))
    a.step(item_frame(900,"bench:bow"));b.step(item_frame(900,"u1:sword"))
 def test_event_two_distinct_visible_boundary_packets(self):
    a=Runner();ep=ChainEventProposer();events=[]
    for fr in [item_frame(100),item_frame(300),item_frame(500,"bench:bow"),item_frame(700,"bench:bow")]:
        o,r,_=a.step(fr,False);events+=ep.step(fr,o,r)
    self.assertEqual(len(events),1);z=events[0];self.assertEqual((z["lower_pts"],z["upper_pts"],z["available_pts"]),(300,500,700));self.assertFalse(z["event_confirmed"]);self.assertFalse(z["action_confirmed"])
 def test_event_no_bridge_visible_missing(self):
    a=Runner();ep=ChainEventProposer();ev=[]
    for fr in [item_frame(100),item_frame(300),item_frame(400,missing=True),item_frame(500,"bench:bow"),item_frame(700,"bench:bow")]:
        o,r,_=a.step(fr,False);ev+=ep.step(fr,o,r)
    self.assertEqual(ev,[])
 def test_event_duplicate_not_confirmation(self):
    a=Runner();ep=ChainEventProposer();ev=[]
    for fr in [item_frame(100),item_frame(300),item_frame(500,"bench:bow",token=5),item_frame(700,"bench:bow",token=5)]:
        o,r,_=a.step(fr,False);ev+=ep.step(fr,o,r)
    self.assertEqual(ev,[])
 def test_generator_original_valid_digest(self):
    e=episode("chain_train_stale",0,steps=32);verify_episode({k:e[k] for k in ("episode_id","source_sha256","frames","dataset_class")})
    for fr in e["frames"]:validate_frame(fr)
 def test_sensor_eligibility_requires_distinct(self):
    frames=[item_frame(100),item_frame(300),item_frame(500,"bench:bow"),item_frame(700,"bench:bow")]
    ev={"field":"item","old":"bench:sword","new":"bench:bow","pts":500}
    self.assertEqual(sensor_eligible({"frames":frames,"events":[ev]}),{0})
    frames[3]=item_frame(700,"bench:bow",token=500)
    self.assertEqual(sensor_eligible({"frames":frames,"events":[ev]}),set())
 def test_label_free_chain_features_identical(self):
    c=json.loads((Path(__file__).resolve().parents[1]/"temporal-gap-v2/results/model.json").read_text())
    base=c["models"]["expanded_gap_aware_strict"];e=episode("chain_train_mixed",0,steps=12)
    x={k:e[k] for k in ("episode_id","source_sha256","frames","dataset_class")};verify_episode(x)
    a,b=chain_episode(e,base),chain_episode(x,base)
    for aa,bb in zip(a,b):self.assertEqual(aa[2:],bb[2:]);self.assertIsNone(bb[1])
 def test_source_ranges_disjoint(self):
    allset=set()
    for c in COHORTS.values():
        for i in range(c["n"]):
            v=(c["base"],c["offset"]+i);self.assertNotIn(v,allset);self.assertGreater(c["offset"],3500);allset.add(v)
if __name__=="__main__":unittest.main()
