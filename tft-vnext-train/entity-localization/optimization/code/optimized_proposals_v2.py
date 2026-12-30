"""Opt-in vectorized implementation of the frozen v2 geometric marker features.
No changed feature definitions or weights. Validate numerical and output parity before use.
"""
import math
import numpy as np
from scipy import ndimage
FEATURE_VERSION='geometric-marker-v2'
# Sufficient statistics in float64 integral form. Original inputs retain float32 pixel transforms.
def integral(a,dtype=np.int64):
 # Row-first prefix uses contiguous scans; exact integer accumulation.
 p=np.cumsum(a,axis=1,dtype=dtype)
 s=np.empty((a.shape[0]+1,a.shape[1]+1),dtype=dtype);s[0,:]=0;s[:,0]=0
 np.cumsum(p,axis=0,dtype=dtype,out=s[1:,1:])
 return s
def rectsum(ii,x0,y0,x1,y1):
 return ii[y1,x1]-ii[y0,x1]-ii[y1,x0]+ii[y0,x0]
def region_features(rgb,boxes,raw):
 H,W=rgb.shape[:2];b=np.asarray(boxes,dtype=np.float64).reshape(-1,4)
 b[:,::2]=np.clip(b[:,::2],0,W);b[:,1::2]=np.clip(b[:,1::2],0,H)
 x0,y0,x1,y1=b.astype(np.intp).T;area=(x1-x0)*(y1-y0);valid=(x1>x0)&(y1>y0)
 out=np.zeros((len(b),8),np.float32)
 if not valid.any():return out
 ids=np.flatnonzero(valid);xx0=x0[ids];yy0=y0[ids];xx1=x1[ids];yy1=y1[ids];den=area[ids]
 # Use integer pixel sufficient statistics to avoid repeated crop-wise normalized float arrays.
 # Differences from float32 reduction are measured by the parity suite. Threshold cutpoints
 # 0.19*765 and 0.26*255 are non-integers, so integer variants preserve mask comparisons.
 small=np.int32 if H*W*765<2**31 else np.int64
 def sums(z,dtype=small):return rectsum(integral(z,dtype),xx0,yy0,xx1,yy1)
 for c in range(3):out[ids,c]=sums(rgb[:,:,c])/den/255.
 mean=sums(raw)/den;var=np.maximum(0,sums(np.square(raw,dtype=np.int32),np.int64)/den-mean*mean)
 out[ids,3]=np.sqrt(var)/765.
 r,g,b=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
 sat=np.maximum(np.maximum(r,g),b)-np.minimum(np.minimum(r,g),b)
 out[ids,4]=sums(raw<=145)/den;out[ids,5]=sums(sat>=67)/den
 wi=np.flatnonzero(valid & (x1-x0>1))
 if len(wi):
  out[wi,6]=rectsum(integral(np.abs(np.diff(raw,axis=1)),small),x0[wi],y0[wi],x1[wi]-1,y1[wi])/((x1[wi]-x0[wi]-1)*(y1[wi]-y0[wi]))/765.
 hi=np.flatnonzero(valid & (y1-y0>1))
 if len(hi):
  out[hi,7]=rectsum(integral(np.abs(np.diff(raw,axis=0)),small),x0[hi],y0[hi],x1[hi],y1[hi]-1)/((x1[hi]-x0[hi])*(y1[hi]-y0[hi]-1))/765.
 return out
def darkness_extensions(luma,box):
 # Preserve exact float64 stripe comparison of reference (including near-equality
 # rounding at 88); an integer inequality changed one historical dark-back feature.
 x0,y0,x1,y1=box;H,W=luma.shape
 ya=max(0,y0-2);yb=min(H,y1+2);lo=max(0,x0-60);hi=min(W,x1+60)
 part=luma[ya:yb,lo:hi]
 stripes=(part.mean(0)>88,part[0]>88,part[-1]>88)
 out=[]
 for mask in stripes:
  l=mask[:x0-lo][::-1];r=mask[x1-lo:]
  ll=np.flatnonzero(l);rr=np.flatnonzero(r)
  out.extend(((int(ll[0]) if len(ll) else len(l))/max(1,x1-x0),(int(rr[0]) if len(rr) else len(r))/max(1,x1-x0)))
 return out
def fast_horizontal_morphology(a):
 """Exactly matches SciPy binary opening (1x4, origin=0) then closing (1x3),
 with false border and asymmetric even-width anchor; parity regression required.
 """
 H,W=a.shape
 p=np.pad(a,((0,0),(2,1)),mode='constant');e=p[:,:W]&p[:,1:W+1]&p[:,2:W+2]&p[:,3:W+3]
 p=np.pad(e,((0,0),(1,2)),mode='constant');d=p[:,:W]|p[:,1:W+1]|p[:,2:W+2]|p[:,3:W+3]
 p=np.pad(d,((0,0),(1,1)),mode='constant');q=p[:,:W]|p[:,1:W+1]|p[:,2:W+2]
 p=np.pad(q,((0,0),(1,1)),mode='constant');return p[:,:W]&p[:,1:W+1]&p[:,2:W+2]
def get_candidates(rgb):
 r,g,b=[rgb[:,:,i].astype(np.int16) for i in range(3)]
 mask=((g>75)&(g-r>23)&(g-b>9))|((r>100)&(r-g>26)&(r-b>23))
 mask=fast_horizontal_morphology(mask)
 labels,_=ndimage.label(mask,structure=np.ones((3,3),bool));H,W=mask.shape
 boxes=[];base=[];regions=[]
 for j,s in enumerate(ndimage.find_objects(labels),1):
  if not s:continue
  yy,xx=s;x0,x1=xx.start,xx.stop;y0,y1=yy.start,yy.stop;w=x1-x0;h=y1-y0
  if not (6<=w<=100 and 1<=h<=16 and w/h>=1.8):continue
  m=labels[s]==j;row=m.sum(1);col=m.sum(0)
  base.append([w,h,w/h,m.mean(),row.std()/(row.mean()+1e-6),col.std()/(col.mean()+1e-6),(x0+x1)/2/W,(y0+y1)/2/H])
  pad=max(3,h//2);regions.extend([(x0,y0,x1,y1),(x0-pad,y0-2*pad,x1+pad,y0),(x0-pad,y1,x1+pad,y1+2*pad),(x0-pad,y0-pad,x1+pad,y1+pad),(x0-w/2,y1+2,x1+w/2,y1+max(14,w)),(x0-w/2,y1+max(14,w),x1+w/2,y1+max(26,2*w))])
  cx=(x0+x1)/2;span=max(14,w*.85);scale=H/640
  regions.extend((cx-span,y1+a*scale,cx+span,y1+b*scale) for a,b in ((0,15),(15,35),(35,60),(60,96)))
  regions.extend([(cx-span*1.65,y1,cx-span*.33,y1+65*scale),(cx+span*.33,y1,cx+span*1.65,y1+65*scale)])
  boxes.append([x0,y0,x1,y1])
 if not boxes:return np.empty((0,110),np.float32),boxes
 raw=r+g+b
 stats=region_features(rgb,regions,raw).reshape(len(boxes),96)
 luma=rgb.mean(axis=2)
 dark=np.array([darkness_extensions(luma,x) for x in boxes],dtype=np.float32)
 f=np.concatenate((np.asarray(base,np.float32),stats,dark),axis=1)
 return f,boxes
def detect_hybrid(rgb,model,threshold):
    """Same learned-marker/heuristic-body candidate semantics, no unused body regression."""
    from localize import baseline_box,iou
    f,markers=get_candidates(rgb);h,w=rgb.shape[:2]
    if not len(markers):return []
    forest=model['classifier']
    score=predict_forest_vectorized(forest,f)[:,1]
    ordered=sorted(((float(score[i]),m) for i,m in enumerate(markers) if score[i]>=threshold),key=lambda x:-x[0])
    out=[]
    for s,marker in ordered:
        if any(iou(marker,p['marker_xyxy'])>.45 for p in out):continue
        out.append({'marker_xyxy':marker,'estimated_body_xyxy':baseline_box(marker,w,h),'marker_score':round(s,6),'zone':'unknown','occupancy':'unknown','entity_kind':'unknown','evidence_status':'unreviewed_candidate'})
    return out
def predict_forest_vectorized(forest,X):
    """Traverse all frozen trees together; preserve original tree accumulation order."""
    n=len(X);starts=forest.ptr[:-1];T=len(starts)
    if n==0:return np.empty((0,forest.value.shape[1]),dtype=np.float64)
    node=np.broadcast_to(starts,(n,T)).copy()
    alive=forest.left[node]>=0
    while alive.any():
        rows,trees=np.nonzero(alive);idx=node[rows,trees]
        nxt=np.where(X[rows,forest.feature[idx]]<=forest.threshold[idx],forest.left[idx],forest.right[idx])
        node[rows,trees]=starts[trees]+nxt
        alive=forest.left[node]>=0
    # add.accumulate, rather than pairwise sum, mirrors one tree at a time.
    return np.add.accumulate(forest.value[node],axis=1,dtype=np.float64)[:,-1,:]/T
