"""Opt-in C11 marker primitives; contain no model, networking, or file writes."""
import ctypes,sys
from pathlib import Path
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;F=P.parent/'fast-region-proposals';sys.path.insert(0,str(F))
from native_marker import load_backend

def load_v2(region_so,parts_so):
    mod=load_backend(region_so);ref=mod.get_candidates
    c=ctypes.CDLL(str(Path(parts_so).resolve()))
    ptr=lambda t,n:np.ctypeslib.ndpointer(dtype=t,ndim=n,flags='C_CONTIGUOUS')
    cint=ctypes.c_int
    c.mask_and_raw.argtypes=[ptr(np.uint8,3),cint,cint,ptr(np.uint8,2),ptr(np.int16,2)];c.mask_and_raw.restype=cint
    c.component_parts.argtypes=[ptr(np.uint8,3),ptr(np.int32,2),cint,cint,ptr(np.int32,2),cint,ptr(np.float32,2),ptr(np.float32,2)];c.component_parts.restype=cint
    def get(rgb):
        if rgb.ndim!=3 or rgb.dtype!=np.uint8 or rgb.shape[2]!=3:return ref(rgb)
        rgb=np.ascontiguousarray(rgb);h,w=rgb.shape[:2]
        if max(h,w)>8192 or min(h,w)<1:return ref(rgb)
        m=np.empty((h,w),np.uint8);raw=np.empty((h,w),np.int16)
        if c.mask_and_raw(rgb,h,w,m,raw):return ref(rgb)
        labels,_=ndimage.label(mod.fast_horizontal_morphology(m.view(bool)),structure=np.ones((3,3),bool))
        rows=[];boxes=[];regions=[]
        for j,s in enumerate(ndimage.find_objects(labels),1):
            if not s:continue
            yy,xx=s;x0,x1=xx.start,xx.stop;y0,y1=yy.start,yy.stop;bw=x1-x0;bh=y1-y0
            if not (6<=bw<=100 and 1<=bh<=16 and bw/bh>=1.8):continue
            rows.append((j,x0,y0,x1,y1));boxes.append([x0,y0,x1,y1])
            pad=max(3,bh//2);regions.extend([(x0,y0,x1,y1),(x0-pad,y0-2*pad,x1+pad,y0),(x0-pad,y1,x1+pad,y1+2*pad),(x0-pad,y0-pad,x1+pad,y1+pad),(x0-bw/2,y1+2,x1+bw/2,y1+max(14,bw)),(x0-bw/2,y1+max(14,bw),x1+bw/2,y1+max(26,2*bw))])
            cx=(x0+x1)/2;span=max(14,bw*.85);scale=h/640
            regions.extend((cx-span,y1+a*scale,cx+span,y1+b*scale) for a,b in ((0,15),(15,35),(35,60),(60,96)))
            regions.extend([(cx-span*1.65,y1,cx-span*.33,y1+65*scale),(cx+span*.33,y1,cx+span*1.65,y1+65*scale)])
        n=len(rows)
        if not n:return np.empty((0,110),np.float32),[]
        base=np.empty((n,8),np.float32);dark=np.empty((n,6),np.float32)
        if c.component_parts(rgb,np.ascontiguousarray(labels,dtype=np.int32),h,w,np.asarray(rows,dtype=np.int32),n,base,dark):return ref(rgb)
        stats=mod.region_features(rgb,regions,raw).reshape(n,96)
        return np.concatenate((base,stats,dark),axis=1),boxes
    mod.get_candidates=get;return mod
