"""Exact regular-lattice rectangle slicing for existing item_shapes; opt-in."""
from pathlib import Path
import sys
import numpy as np
from scipy import ndimage as nd
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'fast-region-proposals'))
from proposals import ious,_sat

def grid(w,h):
    x0,x1=round(.08*w),round(.92*w)
    y0,y1=round(.10*h),round(.80*h)
    return x0,y0,len(range(x0,x1,2)),len(range(y0,y1,2))

def rect_grid(s,g,dl,dt,dr,db):
    x0,y0,nx,ny=g
    def xs(d):return slice(x0+d,x0+d+2*nx,2)
    def ys(d):return slice(y0+d,y0+d+2*ny,2)
    l,r,t,b=xs(dl),xs(dr),ys(dt),ys(db)
    # The subtraction order and float64 SAT are exactly preserved.
    return (s[b,r]-s[t,r]-s[b,l]+s[t,l])/((dr-dl)*(db-dt))

def rect_maps(sx,sy,sl,g,tr):
    a=-tr;b=tr
    return [rect_grid(sx,g,a-1,a,a+2,b),rect_grid(sx,g,b-1,a,b+2,b),
            rect_grid(sy,g,a,a-1,b,a+2),rect_grid(sy,g,a,b-1,b,b+2),
            rect_grid(sl,g,a+1,a+1,b-1,b-1),rect_grid(sl,g,a-3,a-3,b+3,b+3)]

def scores(m):
    ed=np.stack(m[:4])
    sq=np.mean(ed,axis=0)+np.minimum(ed[0],ed[1])*.35+np.minimum(ed[2],ed[3])*.35
    return sq+.2*np.abs(m[4]-m[5])

def item_shapes_stride(image,cap=64):
    if not 0<=cap<=128:raise ValueError("cap must be 0 to 128")
    if cap==0:return []
    sw,sh=image.size
    if sw<96 or sh<72:return []
    w=704;h=round(w*sh/sw)
    if h<160 or h>875:return []
    rgb=np.asarray(image.convert("RGB").resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=rgb@np.array([.299,.587,.114],dtype=np.float32)
    gx=np.max(np.abs(np.diff(rgb,axis=1,prepend=rgb[:,:1])),axis=2)
    gy=np.max(np.abs(np.diff(rgb,axis=0,prepend=rgb[:1,:])),axis=2)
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
