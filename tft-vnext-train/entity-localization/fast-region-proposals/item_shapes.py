"""Local shape-only item-like tile proposals; no icon recognition/holder claims."""
from __future__ import annotations
import numpy as np
from scipy import ndimage as nd
from PIL import Image
from proposals import ious,_sat

def _rect(s,l,t,r,b):
    return (s[b,r]-s[t,r]-s[b,l]+s[t,l])/((r-l)*(b-t))

def item_shapes(image,cap=64):
    if not 0<=cap<=128:raise ValueError("cap must be 0 to 128")
    if cap==0:return []
    sw,sh=image.size
    if sw<96 or sh<72:return []
    w=704;h=round(w*sh/sw)
    if h<160 or h>875:return []
    rgb=np.asarray(image.convert("RGB").resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=rgb@np.array([.299,.587,.114],dtype=np.float32)
    # Chromatic and grayscale differences support colored or dark tile edges.
    gx=np.max(np.abs(np.diff(rgb,axis=1,prepend=rgb[:,:1])),axis=2)
    gy=np.max(np.abs(np.diff(rgb,axis=0,prepend=rgb[:1,:])),axis=2)
    sx,sy,sl=_sat(gx),_sat(gy),_sat(lum)
    yy,xx=np.mgrid[round(.10*h):round(.80*h):2,round(.08*w):round(.92*w):2]
    cand=[]
    for tr in (3,4,5,6,7,8):
        l,t,r,b=xx-tr,yy-tr,xx+tr,yy+tr
        ed=np.stack([_rect(sx,l-1,t,l+2,b),_rect(sx,r-1,t,r+2,b),_rect(sy,l,t-1,r,t+2),_rect(sy,l,b-1,r,b+2)])
        # Opposing edges favor rectangular evidence over a line or sharp corner.
        sq=np.mean(ed,axis=0)+np.minimum(ed[0],ed[1])*.35+np.minimum(ed[2],ed[3])*.35
        inner=_rect(sl,l+1,t+1,r-1,b-1);outer=_rect(sl,l-3,t-3,r+3,b+3)
        d=sq+.2*np.abs(inner-outer)
        inds=np.flatnonzero(d==nd.maximum_filter(d,size=5));inds=inds[np.argsort(-d.ravel()[inds],kind="stable")[:92]]
        for k in inds:
            x=int(xx.ravel()[k]);y=int(yy.ravel()[k])
            cand.append((float(d.ravel()[k]),[x-tr,y-tr,x+tr,y+tr]))
    out=[];kept=[]
    for score,b in sorted(cand,key=lambda x:-x[0]):
        if kept and np.any(ious(b,kept)>.20):continue
        kept.append(b)
        box=[int(round(k*s)) for k,s in zip(b,(sw/w,sh/h,sw/w,sh/h))]
        out.append({"source_item_like_xyxy":box,"ranking_score":score,"identity":None,"equipped":None,"holder_id":None,"status":"unreviewed_candidate"})
        if len(out)==cap:break
    return out
