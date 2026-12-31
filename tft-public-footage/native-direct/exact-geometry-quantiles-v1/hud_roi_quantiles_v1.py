"""Opt-in research-only candidate. Frozen proposal policy, sorted small grayscale ROI."""
from functools import lru_cache
import numpy as np
from scipy.ndimage import label,find_objects
from geometry import REGIONS

@lru_cache(maxsize=2048)
def _indices(n):
    # For the verified NumPy version, scalar float quantiles preserve float32.
    def one(p):
        pos=np.float32(n-1)*np.float32(p)
        i=int(pos)
        return i,min(i+1,n-1),np.float32(pos-i)
    return one(.95),one(.1)

def _lerp(a,b,t):
    # NumPy linear quantile evaluates near the nearer endpoint.
    d=b-a
    return b-d*(np.float32(1)-t) if t>=np.float32(.5) else a+d*t

def tiny_contrast(q):
    # Internal geometry passes finite normalized grayscale from a PIL uint8 crop.
    # Guard dtype/size and library semantics; do not change unverified runtimes.
    if q.dtype!=np.float32 or not (1<=q.size<=1650) or np.__version__!='2.3.5':
        return float(np.quantile(q,.95)-np.quantile(q,.1))
    s=np.sort(q,axis=None)
    if np.isnan(s[-1]): return float('nan')
    h,l=_indices(s.size)
    return float(_lerp(s[h[0]],s[h[1]],h[2])-_lerp(s[l[0]],s[l[1]],l[2]))

def candidate_boxes_exact(im,field,profile_hints,search_region=None):
    """Generate deterministic local typography proposals within one field band. No OCR values.
    profile_hints = geometry-only reviewed glyph location boxes from dev/staged groups.
    """
    a,b,c,d=REGIONS[field] if search_region is None else search_region;crop=im.crop((a,b,c,d));rgb=np.array(crop.convert('RGB'),np.float32)/255;g=rgb@np.array([.299,.587,.114],np.float32);s=rgb.max(2)-rgb.min(2);H,W=g.shape;lo=float(np.quantile(g,.10));hi=float(np.quantile(g,.97));masks=[g>=max(.40,lo+.52*(hi-lo)),g>=max(.52,lo+.66*(hi-lo)),(g>=max(.38,lo+.48*(hi-lo)))&(s<.35)];boxes=set()
    for mask in masks:
        z,n=label(mask);cs=[]
        for ob in find_objects(z):
            if ob is None:continue
            y,x=ob;ww=x.stop-x.start;hh=y.stop-y.start
            if 2<=ww<=36 and 4<=hh<=23:cs.append((x.start,y.start,x.stop,y.stop))
        cs.sort();cs=cs[:100]
        for i,x in enumerate(cs):
            q=list(x);boxes.add(tuple(q))
            for j in range(i+1,min(i+7,len(cs))):
                z=cs[j];gap=z[0]-q[2];over=max(0,min(q[3],z[3])-max(q[1],z[1]));
                if gap>8:break
                if over<.22*min(q[3]-q[1],z[3]-z[1]):continue
                q=[min(q[0],z[0]),min(q[1],z[1]),max(q[2],z[2]),max(q[3],z[3])]
                if q[2]-q[0]<=65:boxes.add(tuple(q))
    allb=[tuple(b) for b in profile_hints]
    hints_centers=[np.array([(u[0]+u[2])/2,(u[1]+u[3])/2]) for u in profile_hints];scale=np.array([40.,18.])
    for x,y,X,Y in boxes:
        B=(max(a,x+a-1),max(b,y+b-1),min(c,X+a+1),min(d,Y+b+1));allb.append(B)
    bounds=[B for B in allb if 0<=B[0]<B[2]<=1280 and 0<=B[1]<B[3]<=720]
    if not bounds:return []
    x0=min(B[0] for B in bounds);y0=min(B[1] for B in bounds);x1=max(B[2] for B in bounds);y1=max(B[3] for B in bounds)
    gray=np.asarray(im.crop((x0,y0,x1,y1)).convert('L'),np.float32)/255
    def fitness(B):
        x,y,X,Y=B;ww=X-x;hh=Y-y
        if not(0<=x<X<=1280 and 0<=y<Y<=720):return -100.
        if not (6<=hh<=25):return -100.
        if field=='phase.round_raw' and not(13<=ww<=49):return -100.
        if field=='lobby.level' and not(5<=ww<=32):return -100.
        if field=='economy.gold' and not(6<=ww<=66):return -100.
        center=np.array([(x+X)/2,(y+Y)/2]);dist=min(float(np.linalg.norm((center-v)/scale)) for v in hints_centers)
        q=gray[y-y0:Y-y0,x-x0:X-x0];contrast=tiny_contrast(q);shape_pen=abs(hh-14)/17;return contrast-dist*.16-shape_pen*.12
    scores={tuple(z):fitness(tuple(z)) for z in set(tuple(z) for z in allb)};ranked=sorted(scores,key=lambda b:(-scores[b],b));out=[]
    for B in ranked:
        if scores[B]<-.2:continue
        # Separate geometry candidates, suppress near duplicates (center or overlap).
        def iou(A,B):
            q=max(0,min(A[2],B[2])-max(A[0],B[0]))*max(0,min(A[3],B[3])-max(A[1],B[1]));return q/max(1,(A[2]-A[0])*(A[3]-A[1])+(B[2]-B[0])*(B[3]-B[1])-q)
        if any(iou(B,e['roi'])>.6 for e in out):continue
        out.append({'roi':list(B),'geometry_score':scores[B],'source':'generated_component_or_reviewed_geometry_hypothesis'});
        if len(out)>=5:break
    return out
