"""Scene-specific candidate geometry only; not a selected augment or canonical identity."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
def locate(im):
    w,h=im.size
    if abs(w/h-16/9)>.06 or min(w,h)<270:return []
    a=np.asarray(im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)).astype(np.float32)
    r,g,b=a.transpose(2,0,1)
    # Distinctive blue/lavender tall rails on a nearly black central card.
    rim=(b>110)&(b>1.17*g)&(b>r*.99)&(b-g>27)&(r>40)
    rim=nd.binary_dilation(rim,iterations=1)
    rim=nd.binary_closing(rim,structure=np.ones((7,3)))
    lab,n=nd.label(rim,structure=np.ones((3,3),bool))
    candidates=[]
    for sl in nd.find_objects(lab):
        if not sl:continue
        yy,xx=sl; bw=xx.stop-xx.start;bh=yy.stop-yy.start
        if not(76<=bw<=206 and 125<=bh<=325 and .4<bw/bh<.88):continue
        if not (18<=xx.start and xx.stop<=622 and 8<=yy.start and yy.stop<350):continue
        patch=a[yy.start+int(.36*bh):yy.start+int(.91*bh),xx.start+int(.15*bw):xx.stop-int(.15*bw)]
        lum=patch.mean(2);dark=(lum<55).mean()
        if dark<.52:continue
        candidates.append((xx.start,yy.start,xx.stop,yy.stop,float(dark)))
    candidates.sort()
    from itertools import combinations
    best=None
    for rr in combinations(candidates,3):
        widths=np.array([v[2]-v[0] for v in rr]);heights=np.array([v[3]-v[1] for v in rr]);tops=[v[1] for v in rr];centers=[(v[0]+v[2])/2 for v in rr];gaps=np.diff(centers)
        if min(gaps)<.82*max(widths) or max(gaps)/min(gaps)>1.20 or max(tops)-min(tops)>12 or max(heights)/min(heights)>1.20 or max(widths)/min(widths)>1.20:continue
        if centers[-1]-centers[0]<200:continue
        score=sum(v[-1] for v in rr)-float(np.std(gaps))/30
        if best is None or score>best[0]:best=(score,rr)
    if best is None:return []
    scale=[w/640,h/360,w/640,h/360];box=lambda z:[round(float(x)*s) for x,s in zip(z,scale)]
    out=[]
    for i,(l,t,r,b,_) in enumerate(best[1]):
        bw=r-l;bh=b-t
        out.append(dict(slot_index=i,card_bbox_xyxy=box([l,t,r,b]),icon_bbox_candidate=box([l+.23*bw,t+.19*bh,l+.77*bw,t+.49*bh]),name_strip_candidate=box([l+.08*bw,t+.45*bh,r-.08*bw,t+.57*bh]),description_strip_candidate=box([l+.08*bw,t+.62*bh,r-.08*bw,t+.91*bh]),canonical_augment_id=None,selection_state='unknown',observed_availability='unverified_candidate'))
    return out
