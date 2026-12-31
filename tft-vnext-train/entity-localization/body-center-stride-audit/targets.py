"""Pure center target encoding for geometry feasibility, no trained model."""
import math
from collections import Counter
import numpy as np

def centers(boxes):
    a=np.asarray(boxes,dtype=np.float64).reshape(-1,4)
    if not np.isfinite(a).all() or np.any(a[:,2:]<=a[:,:2]):raise ValueError('invalid geometry')
    return (a[:,:2]+a[:,2:])*.5

def quantization(boxes,stride,scale=(1.,1.)):
    """Source-native offsets returned; transformed strides may use independent x/y factors."""
    if type(stride) is not int or stride<1 or len(scale)!=2 or not all(math.isfinite(x) and x>0 for x in scale):raise ValueError('invalid scale/stride')
    cc=centers(boxes);sc=np.asarray(scale);p=cc*sc/stride;gr=np.floor(p).astype(int);frac=p-gr
    keys=[tuple(map(int,k)) for k in gr];cells=Counter(keys);members=[cells[k]>1 for k in keys]
    mid=(gr+.5)*stride/sc
    err=np.linalg.norm(mid-cc,axis=1)
    # Full fractional offset can recover center only with a unique assigned slot.
    valid=np.logical_not(members)
    recovered=(gr+frac)*stride/sc
    target_err=np.linalg.norm(recovered-cc,axis=1)
    return dict(cells=len(cells),collision_excess=len(cc)-len(cells),colliding_boxes=sum(members),collision_pairs=sum(n*(n-1)//2 for n in cells.values()),member=np.asarray(members,bool),midpoint_error=err,offset_max_error=float(np.max(target_err[valid])) if valid.any() else None)

def size_bins(boxes):
    a=np.asarray(boxes,dtype=float).reshape(-1,4);side=np.min(a[:,2:]-a[:,:2],axis=1)
    return ['small_lt16' if v<16 else 'medium_16_lt24' if v<24 else 'large_ge24' for v in side]
def neighbor_bins(boxes):
    cc=centers(boxes)
    if len(cc)<2:return ['no_near_reviewed_neighbor']*len(cc)
    d=np.linalg.norm(cc[:,None]-cc[None,:],axis=2);np.fill_diagonal(d,np.inf)
    return ['near_reviewed_neighbor_le24' if v<=24 else 'no_near_reviewed_neighbor' for v in d.min(1)]
