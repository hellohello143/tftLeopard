"""One fixed narrower local peak neighborhood. Frozen scoring and suppression unchanged."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'ridge-stage-loss-audit'))
from trace_ridges import score_map,project,OX,OY
def select(im,cap=16,*,alternative=True,trace=False):
    if not 0<cap<=40:return []
    w,h=im.size
    if w<480 or h<270 or w>800 or h>450 or abs(w/h-16/9)>.04:return []
    s,roi=score_map(im);size=(3,9) if alternative else (5,15)
    peaks=roi&(s>12)&(s==nd.maximum_filter(s,size=size))
    ys,xs=np.nonzero(peaks);order=np.argsort(-s[ys,xs],kind='stable');out=[]
    for i in order:
        x,y=int(xs[i]),int(ys[i])
        if any(abs(x-a)<14 and abs(y-b)<7 for a,b,_ in out):continue
        out.append((x,y,float(s[y,x])))
        if not trace and len(out)>=cap:break
    rows=[dict(body_xyxy=project(x,y,w,h),source_ridge_point=[round((x+OX)*w/640),round((y+OY)*h/360)],score=round(q,3),identity=None,holder=None,cell=None) for x,y,q in out]
    if trace:return dict(raw_peak_count=len(xs),raw_projected_boxes=[project(int(x),int(y),w,h) for y,x in zip(ys,xs)],uncapped_retained=rows)
    return rows
def locate_alt(im,cap=16):return select(im,cap,alternative=True,trace=False)
