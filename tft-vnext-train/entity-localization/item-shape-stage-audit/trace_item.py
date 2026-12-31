"""Exact item_shapes introspection; full-raster and dense ROI geometry ceilings only."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from PIL import Image
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'fast-region-proposals'))
from proposals import ious,_sat
from item_shapes import _rect
def scalar_projection(b,sw,sh,w,h):return [int(round(k*s)) for k,s in zip(b,(sw/w,sh/h,sw/w,sh/h))]
def project_array(box,sw,sh,w,h):
    return np.rint(np.asarray(box,dtype=float).reshape(-1,4)*np.array([sw/w,sh/h,sw/w,sh/h])).astype(np.int32)
def trace(im):
    sw,sh=im.size
    if sw<96 or sh<72:raise ValueError('unsupported source raster')
    w=704;h=round(w*sh/sw)
    if not 160<=h<=875:raise ValueError('unsupported normalized height')
    rgb=np.asarray(im.convert('RGB').resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=rgb@np.array([.299,.587,.114],dtype=np.float32)
    gx=np.max(np.abs(np.diff(rgb,axis=1,prepend=rgb[:,:1])),axis=2)
    gy=np.max(np.abs(np.diff(rgb,axis=0,prepend=rgb[:1,:])),axis=2)
    sx,sy,sl=_sat(gx),_sat(gy),_sat(lum)
    ystart,xstart=round(.10*h),round(.08*w)
    yy,xx=np.mgrid[ystart:round(.80*h):2,xstart:round(.92*w):2]
    cand=[];dense=[];whole=[];peaks=[]
    for tr in (3,4,5,6,7,8):
        l,t,r,b=xx-tr,yy-tr,xx+tr,yy+tr
        dense.append(np.stack([l.ravel(),t.ravel(),r.ravel(),b.ravel()],axis=1))
        yfirst=tr+(ystart-tr)%2;xfirst=tr+(xstart-tr)%2
        wy,wx=np.mgrid[yfirst:h-tr+1:2,xfirst:w-tr+1:2]
        whole.append(np.stack([(wx-tr).ravel(),(wy-tr).ravel(),(wx+tr).ravel(),(wy+tr).ravel()],axis=1))
        ed=np.stack([_rect(sx,l-1,t,l+2,b),_rect(sx,r-1,t,r+2,b),_rect(sy,l,t-1,r,t+2),_rect(sy,l,b-1,r,b+2)])
        sq=np.mean(ed,axis=0)+np.minimum(ed[0],ed[1])*.35+np.minimum(ed[2],ed[3])*.35
        inner=_rect(sl,l+1,t+1,r-1,b-1);outer=_rect(sl,l-3,t-3,r+3,b+3)
        d=sq+.2*np.abs(inner-outer)
        inds=np.flatnonzero(d==nd.maximum_filter(d,size=5))
        peaks.append(dense[-1][inds])
        inds=inds[np.argsort(-d.ravel()[inds],kind='stable')[:92]]
        for k in inds:
            x=int(xx.ravel()[k]);y=int(yy.ravel()[k]);cand.append((float(d.ravel()[k]),[x-tr,y-tr,x+tr,y+tr]))
    out=[];kept=[]
    for score,b in sorted(cand,key=lambda x:-x[0]):
        if kept and np.any(ious(b,np.asarray(kept))>.20):continue
        kept.append(b)
        out.append(dict(source_item_like_xyxy=scalar_projection(b,sw,sh,w,h),ranking_score=score,identity=None,equipped=None,holder_id=None,status='unreviewed_candidate'))
    stages=dict(full_raster_geometry=project_array(np.concatenate(whole),sw,sh,w,h),dense_roi_geometry=project_array(np.concatenate(dense),sw,sh,w,h),all_local_max=project_array(np.concatenate(peaks),sw,sh,w,h),per_scale_top92=project_array([b for _,b in cand],sw,sh,w,h),uncapped_nms=np.asarray([q['source_item_like_xyxy'] for q in out],np.int32).reshape(-1,4))
    for c in (128,64,32,16):stages[f'cap{c}']=stages['uncapped_nms'][:c]
    return out,stages
