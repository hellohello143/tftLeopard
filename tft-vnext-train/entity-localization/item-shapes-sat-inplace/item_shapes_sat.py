"""Opt-in float64 integral allocation variant, preserves accumulation order exactly."""
from pathlib import Path
import sys
import numpy as np
from scipy import ndimage as nd
from PIL import Image
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P.parent/'item-shapes-channel-max'),str(P.parent/'item-shapes-stride'),str(P.parent/'fast-region-proposals')]
from item_shapes_channels import directional_max
from item_shapes_stride import grid,rect_maps,scores
from proposals import ious,_sat

def sat_inplace(a):
    if a.ndim!=2 or a.dtype!=np.float32 or not a.flags.c_contiguous or a.shape[1]!=704 or not 160<=a.shape[0]<=875:
        return _sat(a)
    h,w=a.shape;out=np.empty((h+1,w+1),dtype=np.float64)
    out[0,:]=0.;out[:,0]=0.;inner=out[1:,1:]
    np.cumsum(a,axis=0,dtype=np.float64,out=inner)
    np.cumsum(inner,axis=1,dtype=np.float64,out=inner)
    return out

def item_shapes_sat(image,cap=64):
    if not 0<=cap<=128:raise ValueError("cap must be 0 to 128")
    if cap==0:return []
    sw,sh=image.size
    if sw<96 or sh<72:return []
    w=704;h=round(w*sh/sw)
    if h<160 or h>875:return []
    rgb=np.asarray(image.convert("RGB").resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=rgb@np.array([.299,.587,.114],dtype=np.float32)
    gx=directional_max(rgb,1);gy=directional_max(rgb,0)
    sx,sy,sl=sat_inplace(gx),sat_inplace(gy),sat_inplace(lum)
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
