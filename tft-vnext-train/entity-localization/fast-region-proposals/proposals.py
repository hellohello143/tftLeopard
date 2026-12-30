"""Fast shape/color region proposals; no fitted weights or identity inference.

Boxes use source-coordinate XYXY half-open convention. The bottom-center is
an unverified hint for a separate board-mapping stage, never a known cell.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from PIL import Image
import numpy as np
from scipy import ndimage as nd

def ious(box, other):
    box=np.asarray(box,dtype=float); other=np.asarray(other,dtype=float)
    if not other.size: return np.zeros(0)
    wh=np.maximum(0,np.minimum(box[2:],other[:,2:])-np.maximum(box[:2],other[:,:2]))
    inter=wh[:,0]*wh[:,1]
    return inter/(np.prod(box[2:]-box[:2])+np.prod(other[:,2:]-other[:,:2],axis=1)-inter+1e-12)

def _sat(x):
    return np.pad(x.cumsum(axis=0,dtype=np.float64).cumsum(axis=1),((1,0),(1,0)))
def _avg(s,x,y,wx,hy):
    a=np.clip(x-wx,0,s.shape[1]-1); b=np.clip(x+wx,0,s.shape[1]-1)
    c=np.clip(y-hy,0,s.shape[0]-1); d=np.clip(y+hy,0,s.shape[0]-1)
    return (s[d,b]-s[c,b]-s[d,a]+s[c,a])/np.maximum(1,(d-c)*(b-a))

def proposals(image, cap=24):
    if not 0<=cap<=128: raise ValueError('cap must be in [0,128]')
    if cap==0:return []
    sw,sh=image.size
    if sw<96 or sh<72: return []
    w=448; h=max(2,round(sh*w/sw))
    if h<100 or h>550:return []
    ar=np.asarray(image.convert("RGB").resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    r,g,b=ar.transpose(2,0,1); y=.299*r+.587*g+.114*b
    dy,dx=np.gradient(y); en=np.minimum(np.abs(dx)+np.abs(dy),90)
    sat=np.maximum.reduce([r,g,b])-np.minimum.reduce([r,g,b])
    ii=_sat(en); cc=_sat(sat); lly=_sat(y)
    yy,xx=np.mgrid[round(.13*h):round(.85*h):3,round(.08*w):round(.92*w):3]
    can=[]
    for rx,ry in ((8,11),(11,15),(15,20),(20,26)):
        inside=_avg(ii,xx,yy,rx,ry)
        outer=_avg(ii,xx,yy,2*rx,2*ry)
        center=_avg(lly,xx,yy,rx,ry); around=_avg(lly,xx,yy,2*rx,2*ry)
        sat_diff=np.abs(_avg(cc,xx,yy,rx,ry)-_avg(cc,xx,yy,2*rx,2*ry))
        # Difference rather than absolute gradients rewards boundaries among
        # textured tiles, while retaining a small absolute-structure term.
        sm=inside-outer+.18*inside+.14*np.abs(center-around)+.12*sat_diff
        ix=np.flatnonzero(sm==nd.maximum_filter(sm,size=5))
        ix=ix[np.argsort(-sm.ravel()[ix],kind='stable')[:60]]
        for k in ix:
            x=int(xx.ravel()[k]);yc=int(yy.ravel()[k])
            can.append((float(sm.ravel()[k]),[x-rx,yc-ry,x+rx,yc+ry],"local_contrast"))
    # Narrow colored bars often mark visible units. Their length proposes a
    # scale but does not assert a health value, actor, occupancy or identity.
    mask=((g>r+22)&(g>b+20)&(g>90))|((r>g+34)&(r>b+21)&(r>100))|((r>b+50)&(g>b+45)&(np.abs(r-g)<47))
    mask=nd.binary_opening(nd.binary_closing(mask,structure=np.ones((1,3),bool)),structure=np.ones((1,6),bool))
    labs,n=nd.label(mask,structure=np.ones((3,3),bool))
    for sl in nd.find_objects(labs):
        if sl is None:continue
        ys,xs=sl; bh=ys.stop-ys.start; bw=xs.stop-xs.start; x=(xs.start+xs.stop)/2;yc=(ys.start+ys.stop)/2
        if not(7<=bw<=32 and bh<=5 and bw>=3*bh and .08*w<x<.92*w and .10*h<yc<.77*h):continue
        rw=np.clip(bw*1.55,16,36); rh=np.clip(bw*1.90,22,52)
        yc=ys.stop+rh*.53
        can.append((18+min(10,bw/2)-bh,[x-rw/2,yc-rh/2,x+rw/2,yc+rh/2],"colored_bar_hint"))
    can.sort(key=lambda x:-x[0]); out=[]; kept=[]
    for score,bb,kind in can:
        if kept and np.any(ious(bb,kept)>.30):continue
        a,top,c,d=[int(round(b1*s)) for b1,s in zip(bb,(sw/w,sh/h,sw/w,sh/h))]
        a=max(0,min(sw-1,a));top=max(0,min(sh-1,top));c=max(a+1,min(sw,c));d=max(top+1,min(sh,d))
        kept.append(bb);out.append({"source_body_xyxy":[a,top,c,d],"proposal_kind":kind,"ranking_score":score,
          "foot_anchor_xy":[(a+c)/2,d-1],"anchor_quality":"bbox_heuristic_unverified",
          "identity":None,"occupancy":"unknown","cell":None,"status":"unreviewed_candidate"})
        if len(out)>=cap:break
    return out

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('image',type=Path);ap.add_argument('--cap',type=int,default=24)
    args=ap.parse_args()
    with Image.open(args.image) as im: print(json.dumps(proposals(im,args.cap),allow_nan=False))
