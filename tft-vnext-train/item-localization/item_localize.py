"""Slot hint-conditioned occupancy and geometry. Outputs candidate-only, no item IDs."""
from __future__ import annotations
import numpy as np
from PIL import Image
STATES=['empty','occupied','unknown']
FEATURE_VERSION='item-slot-hint-v1'
def clip(box,w,h):
    x0,y0,x1,y1=box;return [float(max(0,min(w,x0))),float(max(0,min(h,y0))),float(max(0,min(w,x1))),float(max(0,min(h,y1)))]
def roi(rgb,box):
    h,w=rgb.shape[:2];x0,y0,x1,y1=map(int,clip(box,w,h))
    if x1<=x0 or y1<=y0:return None
    return np.asarray(Image.fromarray(rgb[y0:y1,x0:x1]).resize((24,24),Image.Resampling.BILINEAR),dtype=np.float32)/255
def stats(a, channels=None):
    if not a.size:return [0.]*10
    l,s=(a.mean(2),a.max(2)-a.min(2)) if channels is None else channels
    return [*a.mean((0,1)),float(l.std()),float(s.mean()),float((l<.20).mean()),float((l>.72).mean()),float((s>.28).mean()),float(abs(np.diff(l,axis=0)).mean() if l.shape[0]>1 else 0),float(abs(np.diff(l,axis=1)).mean() if l.shape[1]>1 else 0)]
def features(rgb,hint,*,cache_channels=False):
    box=hint['hint_xyxy'];w=box[2]-box[0];h=box[3]-box[1]
    if w<3 or h<3:return None
    inner=roi(rgb,box);context=roi(rgb,[box[0]-.4*w,box[1]-.4*h,box[2]+.4*w,box[3]+.4*h])
    if inner is None or context is None:return None
    a=[float(w),float(h),float(w/h)]
    # Multiple context regions to separate projected slot and nearby interference.
    if cache_channels:
        # Preserve each original channel reduction and the contiguous 2-D
        # intermediate layout before subsequent mean/std/diff operations.
        inner_channels=(inner.mean(2),inner.max(2)-inner.min(2))
        context_channels=(context.mean(2),context.max(2)-context.min(2))
        for region,ch,slice_ in ((inner,inner_channels,np.s_[:,:]),
                (inner,inner_channels,np.s_[5:19,5:19]),(inner,inner_channels,np.s_[:5,:]),
                (inner,inner_channels,np.s_[-5:,:]),(inner,inner_channels,np.s_[:,0:5]),
                (inner,inner_channels,np.s_[:,-5:]),(context,context_channels,np.s_[:,:]),
                (context,context_channels,np.s_[6:18,6:18])):
            a.extend(stats(region[slice_],tuple(np.ascontiguousarray(c[slice_]) for c in ch)))
    else:
        for region in (inner,inner[5:19,5:19],inner[:5],inner[-5:],inner[:,0:5],inner[:,-5:],context,context[6:18,6:18]):
            a.extend(stats(region))
    # Coarse spatial structure normalized to noisy hint.
    for yy in range(0,24,6):
        for xx in range(0,24,6):
            patch=inner[yy:yy+6,xx:xx+6]
            saturation=(np.ascontiguousarray(inner_channels[1][yy:yy+6,xx:xx+6])
                        if cache_channels else patch.max(2)-patch.min(2))
            a.extend([float(patch.mean()),float(saturation.mean())])
    return np.asarray(a,dtype=np.float32)
def heuristic_state(f):
    # All channels from center statistics of noisy hint; fixed hand-tuned toy baseline.
    core=f[13:23]
    if core[5]>.86 and core[4]<.10:return 'empty'
    if core[4]>.26 and core[3]>.11:return 'occupied'
    return 'unknown'
def predict_many(rgb,hints,model,cutoff,baseline=False,*,cache_channels=False):
    H,W=rgb.shape[:2]; raw=[features(rgb,h,cache_channels=cache_channels) for h in hints]
    indices=[j for j,f in enumerate(raw) if f is not None]
    outputs={}
    if not baseline and indices:
        mat=np.stack([raw[j] for j in indices])
        probabilities=model['classifier'].predict_proba(mat); offsets=model['regressor'].predict(mat)
        outputs={j:(p,o) for j,p,o in zip(indices,probabilities,offsets)}
    rows=[]
    for j,hint in enumerate(hints):
        f=raw[j];box=hint['hint_xyxy'];verified=hint.get('geometry_verified') is True
        if f is None:state='unknown';scores=None;b=clip(box,W,H)
        elif baseline:state=heuristic_state(f);scores=None;b=clip(box,W,H)
        else:
            p,o=outputs[j];idx=int(np.argmax(p));state=STATES[idx] if p[idx]>=cutoff else 'unknown';scores={k:float(v) for k,v in zip(STATES,p)}
            x0,y0,x1,y1=box;w=x1-x0;h=y1-y0;dx,dy,ex,ey=o
            b=clip([x0+dx*w,y0+dy*h,x0+ex*w,y0+ey*h],W,H) if state!='unknown' else clip(box,W,H)
        owners=hint.get('owner_candidate_ids',[])
        owner=owners[0] if hint.get('owner_relation_evidenced') is True and isinstance(owners,list) and len(owners)==1 and hint.get('slot_kind')=='equipped' else None
        # Owner is only caller-supplied candidate slot-container owner, not verified item holder.
        rows.append({'hint_id':hint.get('hint_id'),'candidate_bbox_xyxy':b,'proposed_state':state,'slot_state':'unknown','scores_synthetic_only':scores,
            'geometry_verified_by_caller':verified,'zone_candidate':hint.get('slot_kind','unknown'),'owner_candidate_id':owner,
            'holder_unit_id':None,'catalog_id':None,'item_instance_id':None,'occupancy_complete':False,'review_status':'unreviewed_candidate'})
    return rows
def predict_one(rgb,hint,model,cutoff,baseline=False):return predict_many(rgb,[hint],model,cutoff,baseline)[0]
def iou(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));u=max(0,a[2]-a[0])*max(0,a[3]-a[1])+max(0,b[2]-b[0])*max(0,b[3]-b[1])-x*y
    return x*y/u if u else 0
