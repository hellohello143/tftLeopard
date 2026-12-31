"""Frozen score pool with one alternate fixed NMS threshold; no semantics or model change."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from PIL import Image
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'fast-region-proposals'))
from proposals import ious,_sat
from item_shapes import _rect
def pool(image):
    sw,sh=image.size
    if sw<96 or sh<72:return []
    w=704;h=round(w*sh/sw)
    if h<160 or h>875:return []
    rgb=np.asarray(image.convert('RGB').resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=rgb@np.array([.299,.587,.114],dtype=np.float32)
    gx=np.max(np.abs(np.diff(rgb,axis=1,prepend=rgb[:,:1])),axis=2)
    gy=np.max(np.abs(np.diff(rgb,axis=0,prepend=rgb[:1,:])),axis=2)
    sx,sy,sl=_sat(gx),_sat(gy),_sat(lum)
    yy,xx=np.mgrid[round(.10*h):round(.80*h):2,round(.08*w):round(.92*w):2]
    cand=[]
    for tr in (3,4,5,6,7,8):
        l,t,r,b=xx-tr,yy-tr,xx+tr,yy+tr
        ed=np.stack([_rect(sx,l-1,t,l+2,b),_rect(sx,r-1,t,r+2,b),_rect(sy,l,t-1,r,t+2),_rect(sy,l,b-1,r,b+2)])
        sq=np.mean(ed,axis=0)+np.minimum(ed[0],ed[1])*.35+np.minimum(ed[2],ed[3])*.35
        inner=_rect(sl,l+1,t+1,r-1,b-1);outer=_rect(sl,l-3,t-3,r+3,b+3)
        d=sq+.2*np.abs(inner-outer)
        inds=np.flatnonzero(d==nd.maximum_filter(d,size=5));inds=inds[np.argsort(-d.ravel()[inds],kind='stable')[:92]]
        for k in inds:
            x=int(xx.ravel()[k]);y=int(yy.ravel()[k])
            cand.append((float(d.ravel()[k]),[x-tr,y-tr,x+tr,y+tr]))
    return sorted(cand,key=lambda x:-x[0])
def suppress(cand,image_size,cap,alternative):
    sw,sh=image_size;w=704;h=round(w*sh/sw)
    if cap is not None and not 0<=cap<=128:raise ValueError('cap must be 0 to 128')
    if cap==0:return []
    out=[];kept=[];threshold=.50 if alternative else .20
    for score,b in cand:
        if kept and np.any(ious(b,np.asarray(kept))>threshold):continue
        kept.append(b)
        box=[int(round(k*s)) for k,s in zip(b,(sw/w,sh/h,sw/w,sh/h))]
        out.append(dict(source_item_like_xyxy=box,ranking_score=score,identity=None,equipped=None,holder_id=None,status='unreviewed_candidate'))
        if cap is not None and len(out)>=cap:break
    return out
def locate_alt(image,cap=64):return suppress(pool(image),image.size,cap,True)
