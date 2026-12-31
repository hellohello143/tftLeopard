"""Opt-in exact score islands. One center per thresholded connected evidence support."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'ridge-stage-loss-audit'))
from trace_ridges import score_map,project,OX,OY
def representatives(score,roi):
    if score.ndim!=2 or score.shape!=roi.shape:raise ValueError('score/ROI shape mismatch')
    labels,n=nd.label(roi&(score>12),structure=np.ones((3,3),bool));out=[]
    for j,sl in enumerate(nd.find_objects(labels),1):
        if sl is None:continue
        yy,xx=sl;mask=labels[sl]==j;vals=score[sl];coords=np.argwhere(mask)
        peak=vals[mask].max();ties=np.argwhere(mask&(vals==peak))
        center=coords.mean(0);distance=((ties-center)**2).sum(1);best=ties[np.argmin(distance)] # np.argwhere row-major
        y,x=int(best[0])+yy.start,int(best[1])+xx.start
        out.append((x,y,float(peak)))
    out.sort(key=lambda q:(-q[2],q[1],q[0]))
    return out
def separate(reps,cap=None):
    out=[]
    for x,y,s in reps:
        if any((x-a)**2+(y-b)**2<64 for a,b,_ in out):continue
        out.append((x,y,s))
        if cap is not None and len(out)>=cap:break
    return out
def locate_alt(im,cap=16,trace=False):
    if not 0<cap<=40:return []
    w,h=im.size
    if w<480 or h<270 or w>800 or h>450 or abs(w/h-16/9)>.04:return []
    score,roi=score_map(im);raw=representatives(score,roi);keep=separate(raw,None if trace else cap)
    def fmt(q):
        x,y,s=q
        return dict(body_xyxy=project(x,y,w,h),source_ridge_point=[round((x+OX)*w/640),round((y+OY)*h/360)],score=round(s,3),identity=None,holder=None,cell=None)
    out=[fmt(q) for q in keep]
    if trace:return dict(raw=[fmt(q) for q in raw],retained=out)
    return out
