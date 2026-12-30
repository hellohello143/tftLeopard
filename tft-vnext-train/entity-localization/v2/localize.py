"""Synthetic-marker detector. No image-model weights or copyrighted asset training."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
import json

FEATURE_VERSION='geometric-marker-v2'
FEATURE_NAMES=['width','height','aspect','coverage','width_cv','height_cv','x_pos','y_pos']
for region in ('bar_core','above','below','sides','body_top','body_middle'):
    FEATURE_NAMES += [region+'_'+x for x in ('mean_r','mean_g','mean_b','std_luma','dark','saturated','edge_x','edge_y')]
for region in ('body_band0','body_band1','body_band2','body_band3','body_left','body_right'):
    FEATURE_NAMES += [region+'_'+x for x in ('mean_r','mean_g','mean_b','std_luma','dark','saturated','edge_x','edge_y')]
FEATURE_NAMES += ['dark_back_left','dark_back_right','dark_top_left','dark_top_right','dark_bottom_left','dark_bottom_right']


def clip(b,w,h):
    x0,y0,x1,y1=b
    return [float(max(0,min(w,x0))),float(max(0,min(h,y0))),float(max(0,min(w,x1))),float(max(0,min(h,y1)))]

def iou(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0])); y=max(0,min(a[3],b[3])-max(a[1],b[1]))
    area=lambda z:max(0,z[2]-z[0])*max(0,z[3]-z[1])
    u=area(a)+area(b)-x*y
    return x*y/u if u else 0.

def region_stats(rgb,r):
    h,w=rgb.shape[:2]; x0,y0,x1,y1=map(int,clip(r,w,h))
    a=rgb[y0:y1,x0:x1].astype(np.float32)/255
    if a.size==0:return [0.]*8
    lum=a.mean(2); sat=a.max(2)-a.min(2)
    return [*a.mean(axis=(0,1)),float(lum.std()),float((lum<.19).mean()),float((sat>.26).mean()),float(np.abs(np.diff(lum,axis=1)).mean()) if a.shape[1]>1 else 0,float(np.abs(np.diff(lum,axis=0)).mean()) if a.shape[0]>1 else 0]

def get_candidates(rgb):
    """Generate broad chromatic stripe candidates; evidence boxes cover visible color component only."""
    r,g,b=[rgb[:,:,i].astype(np.int16) for i in range(3)]
    mask=((g>75)&(g-r>23)&(g-b>9))|((r>100)&(r-g>26)&(r-b>23))
    # Reduce isolated color pixels. Conservative shape bounds; do not impose known map/HUD layout.
    mask=ndimage.binary_opening(mask,structure=np.ones((1,4),bool))
    mask=ndimage.binary_closing(mask,structure=np.ones((1,3),bool))
    labels,n=ndimage.label(mask,structure=np.ones((3,3),bool))
    H,W=mask.shape
    f=[]; boxes=[]
    for j,s in enumerate(ndimage.find_objects(labels),1):
        if not s:continue
        yy,xx=s; x0,x1=xx.start,xx.stop; y0,y1=yy.start,yy.stop
        w=x1-x0;h=y1-y0
        if not (6<=w<=100 and 1<=h<=16 and w/h>=1.8):continue
        m=(labels[s]==j); row=m.sum(1); col=m.sum(0)
        features=[w,h,w/h,m.mean(),row.std()/(row.mean()+1e-6),col.std()/(col.mean()+1e-6),(x0+x1)/2/W,(y0+y1)/2/H]
        pad=max(3,h//2)
        # Context sizing based on apparent marker size, never on canonical tile geometry.
        regions=[(x0,y0,x1,y1),(x0-pad,y0-2*pad,x1+pad,y0),(x0-pad,y1,x1+pad,y1+2*pad),
                 (x0-pad,y0-pad,x1+pad,y1+pad),(x0-w/2,y1+2,x1+w/2,y1+max(14,w)),
                 (x0-w/2,y1+max(14,w),x1+w/2,y1+max(26,2*w))]
        for reg in regions:features.extend(region_stats(rgb,reg))
        cx=(x0+x1)/2
        span=max(14,w*.85)
        scale=H/640
        for a,b in ((0,15),(15,35),(35,60),(60,96)):
            features.extend(region_stats(rgb,(cx-span,y1+a*scale,cx+span,y1+b*scale)))
        features.extend(region_stats(rgb,(cx-span*1.65,y1,cx-span*.33,y1+65*scale)))
        features.extend(region_stats(rgb,(cx+span*.33,y1,cx+span*1.65,y1+65*scale)))
        lum=rgb[max(0,y0-2):min(H,y1+2),:].mean(axis=2)
        for stripe in (lum.mean(0),lum[:1].mean(0),lum[-1:].mean(0)):
            edge_l=x0
            for z in range(x0-1,max(-1,x0-61),-1):
                if z<0 or stripe[z]>88:break
                edge_l=z
            edge_r=x1
            for z in range(x1,min(W,x1+60)):
                if stripe[z]>88:break
                edge_r=z+1
            features.extend(((x0-edge_l)/max(1,w),(edge_r-x1)/max(1,w)))
        boxes.append([x0,y0,x1,y1]);f.append(features)
    return np.asarray(f,dtype=np.float32).reshape((-1,len(FEATURE_NAMES))),boxes

def baseline_box(marker,w,h):
    x0,y0,x1,y1=marker; cx=(x0+x1)/2; sw=x1-x0
    return clip([cx-.65*sw,y1,cx+.65*sw,y1+2.2*sw],w,h)

def body_from_offsets(marker, offsets,w,h):
    x0,y0,x1,y1=marker; cx=(x0+x1)/2; cy=(y0+y1)/2; marker_width=max(1,x1-x0)
    left,top,right,bottom=offsets
    return clip([cx+left*marker_width,cy+top*marker_width,cx+right*marker_width,cy+bottom*marker_width],w,h)

def detect(rgb, model, threshold, baseline=False):
    f, markers=get_candidates(rgb); h,w=rgb.shape[:2]
    if not len(markers):return []
    if baseline:
        scores=(f[:,2]>=2.8)&(f[:,3]>=.58)&(f[:,0]>=12)&(f[:,1]>=2)&(f[:,1]<=10)
        rows=[(float(scores[i]),m,baseline_box(m,w,h)) for i,m in enumerate(markers) if scores[i]]
    else:
        scores=model['classifier'].predict_proba(f)[:,1]
        offsets=model['regressor'].predict(f)
        rows=[(float(scores[i]),m,body_from_offsets(m,offsets[i],w,h)) for i,m in enumerate(markers) if scores[i]>=threshold]
    out=[]
    for score,marker,body in sorted(rows,key=lambda x:-x[0]):
        if any(iou(marker,p['marker_xyxy'])>.45 for p in out):continue
        out.append({'marker_xyxy':marker,'estimated_body_xyxy':body,'marker_score':round(score,6),'zone':'unknown','occupancy':'unknown','entity_kind':'unknown','evidence_status':'unreviewed_candidate'})
    return out

def match(pred,gt,threshold=.5):
    # Greedy score-order one-to-one match against available labels; no duplicate credits.
    used=set(); hits=0
    for pb in pred:
        options=[(iou(pb,g),i) for i,g in enumerate(gt) if i not in used]
        best=max(options, default=(0,-1))
        if best[0]>=threshold:
            used.add(best[1]);hits+=1
    return hits,len(pred)-hits,len(gt)-hits
