"""Broad-region square candidate discovery. Never implies complete slot geometry."""
from __future__ import annotations
import numpy as np
from item_localize import iou,clip

def integral(a):return np.pad(np.cumsum(np.cumsum(a,0),1),((1,0),(1,0)))
def rect_sum(I,x0,y0,x1,y1):return I[y1,x1]-I[y0,x1]-I[y1,x0]+I[y0,x0]

def discover(rgb,region_xyxy,size_hint=None,max_candidates=12):
    H,W=rgb.shape[:2];x0,y0,x1,y1=map(int,clip(region_xyxy,W,H))
    if x1-x0<7 or y1-y0<7:return []
    a=rgb[y0:y1,x0:x1].astype(np.float32)/255
    l=a.mean(2)
    # Edge contrast across a square frame; include chromatic transitions as well as luma.
    gx=np.abs(np.diff(a,axis=1,prepend=a[:,:1])).mean(2);gy=np.abs(np.diff(a,axis=0,prepend=a[:1])).mean(2)
    Gx=integral(gx);Gy=integral(gy);G=integral((gx+gy)/2)
    h,w=l.shape;m=min(h,w)
    if size_hint:
        sizes=sorted({max(6,round(size_hint*f)) for f in (.7,.85,1.,1.15,1.30) if round(size_hint*f)<=m})
    else:sizes=[s for s in (7,9,12,16,20,24,30,36,44,52) if s<=m]
    proposals=[]
    for s in sizes:
        step=max(2,s//5);t=max(1,s//8)
        xs,ys=np.meshgrid(np.arange(0,w-s+1,step),np.arange(0,h-s+1,step));xx=xs.ravel();yy=ys.ravel()
        if not len(xx):continue
        r=xx+s;b=yy+s
        # Four sides, each measured in an inward strip.
        top=rect_sum(Gy,xx,yy,r,yy+t)/(s*t);bottom=rect_sum(Gy,xx,b-t,r,b)/(s*t)
        left=rect_sum(Gx,xx,yy,xx+t,b)/(s*t);right=rect_sum(Gx,r-t,yy,r,b)/(s*t)
        side=(top+bottom+left+right)/4;minedge=np.minimum.reduce([top,bottom,left,right])
        inn=rect_sum(G,xx+t,yy+t,r-t,b-t)/((s-2*t)**2)
        score=side+.6*minedge-.35*inn
        for j in np.argsort(-score)[:min(120,len(score))]:
            proposals.append((float(score[j]),[int(x0+xx[j]),int(y0+yy[j]),int(x0+r[j]),int(y0+b[j])]))
    out=[]
    for score,box in sorted(proposals,key=lambda z:(-z[0],z[1])):
        if score<0.035:continue
        if any(iou(box,p['hint_xyxy'])>.35 for p in out):continue
        out.append({'hint_id':f'roi-candidate:{len(out):02d}','hint_xyxy':box,'geometric_edge_score':score,'slot_kind':'unknown','geometry_verified':False,'owner_candidate_ids':[],'owner_relation_evidenced':False})
        if len(out)>=max_candidates:break
    return out

def fixed_grid(region,size_hint,max_candidates=12):
    """Cheap centers in a single row/column using approximate ROI and slot scale."""
    x0,y0,x1,y1=map(float,region);w=x1-x0;h=y1-y0;s=max(6,size_hint)
    vertical=h>w;length=h if vertical else w;n=max(1,min(max_candidates,round(length/s)))
    out=[]
    for i in range(n):
        cx=(x0+x1)/2 if vertical else x0+(i+.5)*w/n;cy=y0+(i+.5)*h/n if vertical else (y0+y1)/2
        out.append({'hint_id':f'fixed-grid:{i:02d}','hint_xyxy':[cx-s/2,cy-s/2,cx+s/2,cy+s/2],'slot_kind':'unknown','geometry_verified':False,'owner_candidate_ids':[],'owner_relation_evidenced':False})
    return out
