"""Geometric overlays only. Dark rectangular evidence does not prove a tooltip type."""
from PIL import Image
from scipy import ndimage as nd
import numpy as np
def locate(im):
    w,h=im.size;a=np.asarray(im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR))
    if abs(w/h-16/9)>.06 or w<480:return []
    ch=a.astype(np.float32); lum=.30*ch[:,:,0]+.59*ch[:,:,1]+.11*ch[:,:,2]
    all=[]
    for val in (25,38,52):
        mask=(lum<val)
        # Horizontal row-gap filling reconnects white writing without fusing
        # nearby panels vertically. Stable horizontal spans vote for a panel.
        from collections import Counter
        z=nd.binary_closing(mask,structure=np.ones((1,13)))
        spans=Counter()
        for row in range(24,294):
            v=np.diff(np.r_[False,z[row],False].astype(np.int8))
            for l,r in zip(np.flatnonzero(v==1),np.flatnonzero(v==-1)):
                if 65<=r-l<=285 and 70<=l<r<=625:spans[(round(l/3)*3,round(r/3)*3)]+=1
        for (l,r),cnt in spans.most_common(50):
            if cnt<8:continue
            sub=z[:,l+2:r-2];valid=(sub.mean(1)>.77);valid[:24]=False;valid[294:]=False
            valid=nd.binary_closing(valid,structure=np.ones(9));delta=np.diff(np.r_[False,valid,False].astype(np.int8))
            for t,b in zip(np.flatnonzero(delta==1),np.flatnonzero(delta==-1)):
                bw=r-l;bh=b-t
                if not (38<=bh<=230 and .30<bw/bh<4):continue
                yy,xx=slice(t,b),slice(l,r)
                patch=lum[yy,xx];fill=float((patch<val).mean())
                if fill<.72:continue
                near=np.concatenate((patch[:4,:].ravel(),patch[-4:,:].ravel(),patch[:,:4].ravel(),patch[:,-4:].ravel()))
                if float((near<val+12).mean())<.73:continue
                # Verify text-like small horizontal contrast, rejecting purely empty arena decorations.
                sub=patch[5:-5,5:-5]
                white=(sub>max(80,val+48)).mean()
                if white<.007 or white>.30:continue
                score=fill+.3*min(float(white)*10,1)
                all.append((score,l,t,r,b))
    out=[];seen=[]
    for score,l,t,r,b in sorted(all,reverse=True):
        if any(abs(l-x)<6 and abs(t-y)<6 and abs(r-u)<6 and abs(b-v)<6 for x,y,u,v in seen):continue
        seen.append([l,t,r,b]);bw=r-l;bh=b-t
        sx=w/640;sy=h/360;scale=lambda m:[round(x*(sx if i%2==0 else sy)) for i,x in enumerate(m)]
        out.append(dict(bbox_xyxy=scale([l,t,r,b]),header_candidate=scale([l+3,t+2,r-3,t+min(31,max(17,.19*bh))]),icon_candidate=scale([l+3,t+3,l+min(30,.28*bw),t+min(31,.40*bh)]),kind='dark_text_overlay_candidate',rank_score=round(score,4),canonical_item_id=None,canonical_augment_id=None,holder=None,selection=None))
        if len(out)>=5:break
    return out
