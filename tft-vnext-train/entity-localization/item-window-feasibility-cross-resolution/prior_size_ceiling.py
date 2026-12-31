"""Ideal-center width-only size prior ceiling; never runs a detector."""
from pathlib import Path
import json,hashlib,numpy as np
R=Path.cwd();p=R/'tft-vnext-train/modern-global-acquisition';e=R/'tft-vnext-train/entity-localization'
def get(f,s):
 b=f.read_bytes();assert hashlib.sha256(b).hexdigest()==s;return json.loads(b)
def run():
 old=get(p/'PRIVATE-body-item-sprint-firstreview-frozen.json','2e6a86c1ce4eda6eea1a35bc993cdf2aab2fd4bedec54ad36c273d3f9d0d1010')
 rat=[((q['bbox_xyxy_half_open'][2]-q['bbox_xyxy_half_open'][0])+(q['bbox_xyxy_half_open'][3]-q['bbox_xyxy_half_open'][1]))/2/f['source_dimensions'][0] for f in old for q in f['item_icon_candidates'] if q['holder_relation_status']=='approximate_adjacency_candidate_not_verified'];assert len(rat)==116
 prior=float(np.median(rat))
 a=get(e/'editorial-item-geometry/private/frozen-review-v1.json','9a8bb3a1f3cacbddc2617f2ec4ea83a3f868e34dcd65a278f9dc1015f5a809df')
 b=get(p/'private/ggfactory-dec30-vladimir/BLIND-RECEIPT.json','d25a2e2ad10d893921248f2a017534fc17425eed73bb6a83b7fc4edcc09de356')
 c=get(p/'private/dec29-30-publisher-redacted/BLIND-ITEM-RECEIPT.json','2a1d023f0e6be8da840ce0175755e2243375b2cc85eca0fabe29b7c7fddd1995')
 out={}
 for name,width,refs in [('editorial_world',1024,[q for f in a['frames'] for g in f['group_boxes'] if not g.get('panel',False) for q in g['visible']]),('crowd_1600',1600,[q['xyxy'] for q in b['full_square']]),('cropped_combat_1280',1280,[q['xyxy'] for q in c['combat']['full_square']])]:
  side=round(prior*width);bounds=[]
  for l,t,r,bt in refs:
   w,h=r-l,bt-t;vals=[]
   for W in (side,side-1):
    for H in (side,side-1):
     inter=min(W,w)*min(H,h);vals.append(inter/(w*h+W*H-inter))
   bounds.append(max(vals))
  out[name]={'references':len(refs),'fixed_median_side_px':side,'ideal_iou_ceiling_ge_0_5':sum(x>=.5 for x in bounds),'min_bound':round(min(bounds),3),'max_bound':round(max(bounds),3)}
 return {'scope':'Already exposed frozen nonexhaustive approximate item-like refs; ideal unconstrained-center area/Iou upper bound, parity sides; no detector output, identity, occupancy, training or qualification','prior_count':len(rat),'prior_normalized_median':prior,'cohorts':out}
if __name__=='__main__':print(json.dumps(run(),indent=2))
