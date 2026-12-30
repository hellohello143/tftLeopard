"""Offline candidate-only CLI on user-authorized recorded frame. No extraction or network."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image
import numpy as np
from localize import detect,baseline_box,get_candidates,body_from_offsets
from weights import load
P=Path(__file__).resolve().parent
MODES=('learned','heuristic','learned-marker-heuristic-body','heuristic-marker-learned-body')
def run_mode(rgb,model,cutoff,mode):
    h,w=rgb.shape[:2]
    if mode=='learned':return detect(rgb,model,cutoff,False)
    if mode=='heuristic':return detect(rgb,model,cutoff,True)
    if mode=='learned-marker-heuristic-body':
        return [dict(x,estimated_body_xyxy=baseline_box(x['marker_xyxy'],w,h)) for x in detect(rgb,model,cutoff,False)]
    if mode=='heuristic-marker-learned-body':
        f,proposals=get_candidates(rgb);mapping={tuple(b):i for i,b in enumerate(proposals)}
        offsets=model['regressor'].predict(f) if len(f) else []
        return [dict(x,estimated_body_xyxy=body_from_offsets(x['marker_xyxy'],offsets[mapping[tuple(x['marker_xyxy'])]],w,h)) for x in detect(rgb,model,cutoff,True)]
    raise ValueError(mode)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('image',type=Path);p.add_argument('--mode',choices=MODES,default='learned');p.add_argument('--baseline',action='store_true',help='Alias for heuristic mode');a=p.parse_args()
    mode='heuristic' if a.baseline else a.mode
    m,cut=load(P/'weights.npz');rgb=np.asarray(Image.open(a.image).convert('RGB'))
    out={'schema':'entity-localization-candidates/1','source_sha256':hashlib.sha256(a.image.read_bytes()).hexdigest(),'source_dimensions':[rgb.shape[1],rgb.shape[0]],'method':mode,'model_sha256':hashlib.sha256((P/'weights.npz').read_bytes()).hexdigest() if mode!='heuristic' else None,'candidate_score_meaning':'marker-like score calibrated on synthetic examples only, not real-game confidence or certainty of identity' if mode.startswith('learned') else 'heuristic stripe condition only','coordinate_convention':'zero-based, half-open source pixel xyxy','threshold':cut if mode.startswith('learned') else None,'review_required':True,'candidate_list_is_complete':False,'visibility_and_occupancy':'unknown','box_status':'estimated body proposal, not canonical evidence annotation','candidates':run_mode(rgb,m,cut,mode)}
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
