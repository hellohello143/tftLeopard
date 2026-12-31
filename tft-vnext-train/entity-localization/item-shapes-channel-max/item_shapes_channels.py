"""Exact color-gradient max using reusable float32 planes; opt-in post-stride candidate."""
from pathlib import Path
import sys
import numpy as np
from scipy import ndimage as nd
from PIL import Image
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P.parent/'item-shapes-stride'),str(P.parent/'fast-region-proposals')]
from item_shapes_stride import grid,rect_maps,scores
from proposals import ious,_sat

def directional_max(rgb,axis):
    """Input must be finite RGB cast from uint8 to float32. Exact max abs first diff."""
    if rgb.ndim!=3 or rgb.shape[2]!=3 or rgb.dtype!=np.float32 or axis not in (0,1):
        raise ValueError('RGB float32 image and spatial axis required')
    # Explicit positive zero matches abs(diff(leading same pixel)).
    out=np.zeros(rgb.shape[:2],dtype=np.float32);tmp=np.empty_like(out)
    if axis==1:
        target=out[:,1:];scratch=tmp[:,1:]
        def diff(c,z):np.subtract(rgb[:,1:,c],rgb[:,:-1,c],out=z)
    else:
        target=out[1:,:];scratch=tmp[1:,:]
        def diff(c,z):np.subtract(rgb[1:,:,c],rgb[:-1,:,c],out=z)
    diff(0,target);np.abs(target,out=target)
    for c in (1,2):
        diff(c,scratch);np.abs(scratch,out=scratch);np.maximum(target,scratch,out=target)
    return out

def item_shapes_channels(image,cap=64):
    if not 0<=cap<=128:raise ValueError("cap must be 0 to 128")
    if cap==0:return []
    sw,sh=image.size
    if sw<96 or sh<72:return []
    w=704;h=round(w*sh/sw)
    if h<160 or h>875:return []
    rgb=np.asarray(image.convert("RGB").resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=rgb@np.array([.299,.587,.114],dtype=np.float32)
    gx=directional_max(rgb,1);gy=directional_max(rgb,0)
    sx,sy,sl=_sat(gx),_sat(gy),_sat(lum)
    g=grid(w,h);x0,y0,nx,ny=g;cand=[]
    for tr in (3,4,5,6,7,8):
        d=scores(rect_maps(sx,sy,sl,g,tr))
        inds=np.flatnonzero(d==nd.maximum_filter(d,size=5));inds=inds[np.argsort(-d.ravel()[inds],kind="stable")[:92]]
        for k in inds:
            row,col=divmod(int(k),nx);x=x0+2*col;y=y0+2*row
            cand.append((float(d.ravel()[k]),[x-tr,y-tr,x+tr,y+tr]))
    out=[];kept=[]
    for score,b in sorted(cand,key=lambda x:-x[0]):
        if kept and np.any(ious(b,kept)>.20):continue
        kept.append(b)
        box=[int(round(k*s)) for k,s in zip(b,(sw/w,sh/h,sw/w,sh/h))]
        out.append({"source_item_like_xyxy":box,"ranking_score":score,"identity":None,"equipped":None,"holder_id":None,"status":"unreviewed_candidate"})
        if len(out)==cap:break
    return out
