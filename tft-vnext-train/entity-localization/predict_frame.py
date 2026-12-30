"""Offline candidate-only CLI on user-authorized recorded frame. No extraction or network."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image
import numpy as np
from localize import detect
from weights import load
P=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('--baseline',action='store_true')
    args=p.parse_args()
    model,cutoff=load(P/'weights.npz')
    rgb=np.asarray(Image.open(args.image).convert('RGB'))
    out={'schema':'entity-localization-candidates/1','source_sha256':hashlib.sha256(args.image.read_bytes()).hexdigest(),'source_dimensions':[rgb.shape[1],rgb.shape[0]],'method':'heuristic' if args.baseline else 'synthetic-trained-marker-forest','candidate_score_meaning':'marker-like score calibrated on synthetic examples only, not real-game confidence or certainty of identity','coordinate_convention':'zero-based, half-open source pixel xyxy, marker and inferred body separate','threshold':None if args.baseline else cutoff,'review_required':True,'candidate_list_is_complete':False,'visibility_and_occupancy':'unknown','box_status':'estimated body proposal, not canonical evidence annotation','candidates':detect(rgb,model,cutoff,args.baseline)}
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
