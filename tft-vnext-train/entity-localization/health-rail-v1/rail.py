"""Low-saturation health-rail proposals; no HP, identity or occupancy claims."""
from __future__ import annotations
import numpy as np
from PIL import Image
from scipy import ndimage as nd

def candidate_features(image,limit=96):
    sw,sh=image.size;w=512;h=max(2,round(w*sh/sw))
    if h<120 or h>560:return np.zeros((0,37),np.float32),[],(w,h)
    ar=np.asarray(image.convert('RGB').resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)
    lum=ar@np.array([.299,.587,.114],dtype=np.float32)
    dy=np.max(np.abs(np.diff(ar,axis=0,prepend=ar[:1])),axis=2)
    dx=np.max(np.abs(np.diff(ar,axis=1,prepend=ar[:,:1])),axis=2)
    oriented=(dy>12)&(dy>dx*.64);can=[];top=max(6,round(h*.049));bottom=min(h-12,round(h*.80))
    left=round(w*.06);right=round(w*.94)
    for width in (15,21,27):
        edge=nd.uniform_filter1d(np.minimum(dy,105),width,axis=1)
        coherence=nd.uniform_filter1d(oriented.astype(np.float32),width,axis=1)
        for dh in (2,3,5):
            first=edge[top:bottom,left:right];last=edge[top+dh:bottom+dh,left:right]
            orient=np.minimum(coherence[top:bottom,left:right],coherence[top+dh:bottom+dh,left:right])
            score=np.minimum(first,last)+.20*(first+last)+18*orient
            ismax=(score==nd.maximum_filter(score,size=(3,9)))&(orient>.23)&(score>25.)
            flat=np.flatnonzero(ismax);flat=flat[np.argsort(-score.ravel()[flat],kind='stable')[:50]]
            yy,xx=np.unravel_index(flat,score.shape)
            for y,x,k in zip(yy+top,xx+left,flat):
                can.append((float(score.ravel()[k]),int(x-width//2),int(y),int(x-width//2+width),int(y+dh)))
    selected=[]
    for score,l,t,r,b in sorted(can,key=lambda q:-q[0]):
        cy=(t+b)/2;cx=(l+r)/2
        if any(abs(cy-(ot+ob)/2)<4 and abs(cx-(ol+orr)/2)<.59*min(r-l,orr-ol) for _,ol,ot,orr,ob in selected):continue
        selected.append((score,l,t,r,b))
        if len(selected)>=limit:break
    feat=[];boxes=[]
    for score,l,t,r,b in selected:
        # Profile and context for both borders, interior, and immediate surround.
        f=[score/150,(r-l)/30,(b-t)/6]
        for ya,yb in [(t-3,t),(t-1,t+1),(t,b),(b-1,b+1),(b,b+3)]:
            patch=ar[ya:yb,l:r];ll=lum[ya:yb,l:r];v=dy[ya:yb,l:r];g=dx[ya:yb,l:r]
            f.extend((ll.mean()/255,ll.std()/95,(patch.max(2)-patch.min(2)).mean()/180,
                      v.mean()/75,g.mean()/75,(ll<55).mean()))
        inner=ar[t:b,l:r].mean((0,1))
        f.extend(((inner[0]-inner[1])/160,(inner[1]-inner[2])/160,
                  dx[t:b,max(0,l-2):l+2].mean()/75,dx[t:b,r-2:r+2].mean()/75))
        feat.append(f);boxes.append([l,t,r,b])
    return np.asarray(feat,np.float32).reshape(-1,37),boxes,(w,h)
def body_from_rail(bb,size,grid):
    w,h=size;gw,gh=grid;l,t,r,b=bb
    l,t,r,b=l*w/gw,t*h/gh,r*w/gw,b*h/gh
    width=r-l;cx=(l+r)/2
    bw=width*.98;bh=width*(1.12+.23*b/h)
    x=max(0,min(w-1,round(cx-bw/2)));y=max(0,min(h-1,round(b+.065*width)))
    u=max(x+1,min(w,round(cx+bw/2)));v=max(y+1,min(h,round(y+bh)))
    return [x,y,u,v]
def detect(im,artifact,cap=24):
    f,boxes,grid=candidate_features(im)
    if len(f)==0:return []
    scores=artifact['model'].predict_proba(f)[:,1];order=np.argsort(-scores,kind='stable')
    return [dict(body_xyxy=body_from_rail(boxes[j],im.size,grid),rail_xyxy_scaled=boxes[j],grid_size=list(grid),
           rank_score=float(scores[j]),identity=None,occupancy='unknown') for j in order[:cap] if scores[j]>=artifact['threshold']]
