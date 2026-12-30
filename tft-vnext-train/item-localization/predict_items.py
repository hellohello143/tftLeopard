"""Offline slot-candidate utility. Requires supplied slot hints or broad container ROI.
No canonical item, holder, occupancy or identity claim. Review recorded images only.
"""
from pathlib import Path
import argparse,json,hashlib,math
import numpy as np
from PIL import Image
from weights import load
from item_localize import predict_many
from slot_discovery import discover,fixed_grid
P=Path(__file__).resolve().parent
def validate_hint(r,w,h):
    b=r.get('hint_xyxy')
    if not isinstance(b,list) or len(b)!=4 or any(type(v) not in (float,int) or not math.isfinite(v) for v in b):raise ValueError('Expected finite hint_xyxy [x0,y0,x1,y1]')
    if not (0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h):raise ValueError('Hint outside source image; supply source-native coordinates')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('image',type=Path)
    opt=ap.add_mutually_exclusive_group(required=True);opt.add_argument('--hints',type=Path);opt.add_argument('--container-roi',nargs=4,type=float)
    ap.add_argument('--size-hint',type=float);ap.add_argument('--baseline',action='store_true');ap.add_argument('--fixed-grid',action='store_true');ap.add_argument('--guard',action='store_true')
    a=ap.parse_args();img=Image.open(a.image).convert('RGB');w,h=img.size;rgb=np.asarray(img)
    if a.hints:
        hints=json.loads(a.hints.read_text());assert isinstance(hints,list)
        for r in hints:validate_hint(r,w,h)
        mode='caller_slot_geometry_hints'
    else:
        roi=a.container_roi;validate_hint({'hint_xyxy':roi},w,h)
        if a.fixed_grid:
            if not a.size_hint or a.size_hint<=0:raise ValueError('fixed grid requires approximate positive --size-hint')
            hints=fixed_grid(roi,a.size_hint);mode='broad_roi_fixed_grid'
        else:hints=discover(rgb,roi,a.size_hint);mode='broad_roi_edge_candidates'
    model,cut=load(P/'items_weights.npz')
    rows=predict_many(rgb,hints,model,cut,a.baseline)
    guard=None
    if a.guard and not a.baseline:
        from conservative_guard import guarded
        guard=json.loads((P/'conservative_guard.json').read_text())['guard']
        for r in rows:r['guarded_proposed_state']=guarded(r,**guard)
    print(json.dumps({'schema':'item-slot-candidate/v1','image_sha256':hashlib.sha256(a.image.read_bytes()).hexdigest(),'source_dimensions':[w,h],
      'proposal_mode':mode,'selector':'fixed_color_heuristic' if a.baseline else 'synthetic_trained_classifier_regressor','weight_sha256':hashlib.sha256((P/'items_weights.npz').read_bytes()).hexdigest() if not a.baseline else None,
      'synthetic_guard':guard,'review_required':True,'candidate_list_complete':False,'canonical_occupancy':'unknown','canonical_item_identity':None,
      'owner_basis':'candidate container relationship only from caller-supplied unambiguous evidence; no verified holder ID',
      'score_meaning':'synthetic geometry/occupancy score only, not actual TFT item confidence',
      'coords':'half-open source raster xyxy','candidates':rows},indent=2))
if __name__=='__main__':main()
