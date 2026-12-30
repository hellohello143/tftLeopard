"""Replay a verified generated sensor episode without reading its gold. Prefix safe.
Example: python infer.py --input fixtures/test.jsonl --model final-results/model.json
Output is candidate observations/interval hypotheses, NEVER game facts."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from simulate import digest,FIELDS
from temporal import Observer,EventProposer

def verify_episode(e):
    if e.get("dataset_class")!="synthetic_only" or not e.get("frames") or "gold" in e or "events" in e:
        raise ValueError("provide a generated, label-free packet episode")
    raw=[]
    for f in e["frames"]:
        if f.get("source_sha256")!=e.get("source_sha256") or f.get("episode_id")!=e["episode_id"] or f.get("grant_scope")!="generated_original_local_training":
            raise ValueError("source, episode or rights mismatch")
        raw.append({k:v for k,v in f.items() if k not in ("source_sha256","grant_scope")})
    if digest(raw)!=e["source_sha256"]: raise ValueError("source packet digest mismatch")
def infer(e,card,model_name="trained_causal"):
    verify_episode(e)
    model=card["models"][model_name];policy=card["policies"][model_name]
    ob=Observer(model,{f:policy[f]["threshold"] for f in FIELDS},{f:policy[f]["margin"] for f in FIELDS})
    ep=EventProposer()
    for frame in e["frames"]:
        out,reset=ob.step(frame);events=ep.step(frame,out,reset)
        yield {"episode_id":e["episode_id"],"source_sha256":frame["source_sha256"],"pts":frame["pts"],"time_base":frame["time_base"],
               "scope":"synthetic_proposal_only","observations":out,"events":events}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--input",type=Path,required=True);ap.add_argument("--model",type=Path,required=True)
    ap.add_argument("--model-name",default="trained_causal");ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args();card=json.loads(a.model.read_text())
    with a.input.open() as f,a.out.open("x") as g:
        for line in f:
            for row in infer(json.loads(line),card,a.model_name):g.write(json.dumps(row,separators=(",",":"))+"\n")
if __name__=="__main__":main()
