"""Verified generated-only replay of current candidate and interval hypotheses."""
import argparse,json,hashlib
from pathlib import Path
from chain_model import chain_episode,rank_chain,predict,ChainEventProposer
from train_chain import event_probability,LOW
from infer import verify_episode

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def infer(e,base_card,field_card,event_card=None,field_policy="strict",verifier="robust"):
    verify_episode(e);base=base_card["models"][field_card["base_model_name"]];m=field_card["model"]
    rows=chain_episode(e,base);pr=rank_chain(rows,m);prop=ChainEventProposer()
    for (frame,_,_,_,_,reset),r in zip(rows,pr):
        state=predict(frame,r,field_card["policies"][field_policy],field_policy!="strict_no_item_gate")
        # Low threshold pass is exposed ONLY as interval candidate input, never
        # used to increase the strict field output or promote observed actions.
        permissive=predict(frame,r,LOW,False);events=prop.step(frame,permissive,reset)
        if event_card is not None:
            for event in events:
                p=event_probability(event_card["event_models"][verifier],event)
                event["event_verifier_score"]=round(p,8)
                event["event_verifier_retained"]=p>=event_card["event_policies"][verifier]["threshold"]
                event["event_confirmed"]=False;event["action_confirmed"]=False
        yield {"episode_id":e["episode_id"],"source_sha256":frame["source_sha256"],"pts":frame["pts"],"time_base":frame["time_base"],"scope":"generated_candidate_only",
               "observations":state,"event_candidates":events}
def main():
    p=argparse.ArgumentParser()
    for name in ("input","base","field-model","out"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--event-model",type=Path);p.add_argument("--field-policy",default="strict");p.add_argument("--verifier",default="robust");a=p.parse_args()
    bc=json.loads(a.base.read_text());fc=json.loads(a.field_model.read_text())
    if fc["base_model_sha256"]!=sha(a.base):raise ValueError("base checkpoint mismatch")
    ec=None
    if a.event_model:
        ec=json.loads(a.event_model.read_text())
        if ec["field_model_sha256"]!=sha(a.field_model) or ec["base_model_sha256"]!=sha(a.base):raise ValueError("event checkpoint mismatch")
    with a.input.open() as f,a.out.open("x") as g:
        for l in f:
            for row in infer(json.loads(l),bc,fc,ec,a.field_policy,a.verifier):g.write(json.dumps(row,separators=(",",":"))+"\n")
if __name__=="__main__":main()
