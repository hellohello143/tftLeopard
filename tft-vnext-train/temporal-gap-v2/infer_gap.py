"""Label-free generated sensor replay for frozen gap-aware model."""
import argparse,json,hashlib
from pathlib import Path
from gap_model import GapObserver
from infer import verify_episode
from temporal import EventProposer

def infer(e,card,model_name):
    verify_episode(e);ob=GapObserver(card["models"][model_name],card["policies"][model_name]);ep=EventProposer()
    for frame in e["frames"]:
        o,reset=ob.step(frame);events=ep.step(frame,o,reset)
        yield {"episode_id":e["episode_id"],"source_sha256":frame["source_sha256"],"pts":frame["pts"],"time_base":frame["time_base"],
               "scope":"synthetic_proposal_only","observations":o,"events":events}
def main():
    a=argparse.ArgumentParser();a.add_argument("--input",type=Path,required=True);a.add_argument("--model",type=Path,required=True)
    a.add_argument("--model-name",default="expanded_gap_aware_strict");a.add_argument("--out",type=Path,required=True);p=a.parse_args()
    card=json.loads(p.model.read_text())
    with p.input.open() as f,p.out.open("x") as g:
        for line in f:
            for row in infer(json.loads(line),card,p.model_name):g.write(json.dumps(row,separators=(",",":"))+"\n")
if __name__=="__main__":main()
