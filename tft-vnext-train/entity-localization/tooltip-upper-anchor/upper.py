"""Partial panel header locator. No estimate of unseen panel extent or semantic state."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from collections import Counter
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'tooltip-header-adaptive'))
from header import region
def locate(im,cap=8):
    w,h=im.size
    if w<480 or abs(w/h-16/9)>.08:return []
    a=np.asarray(im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)).astype(np.float32)
    lum=a.mean(2);sat=a.max(2)-a.min(2)
    candidates=[]
    for threshold in (27,44,60):
        # Detect the right-side text span even if colored item icon occludes the left half.
        mask=nd.binary_closing(lum<threshold,structure=np.ones((1,9)))
        spans=Counter()
        for y in range(22,318):
            v=np.diff(np.r_[False,mask[y],False].astype(np.int8))
            for x,r in zip(np.flatnonzero(v==1),np.flatnonzero(v==-1)):
                if 48<=r-x<=284 and 6<=x<r<636:spans[(round(x/4)*4,round(r/4)*4)]+=1
        for (x,r),n in spans.most_common(60):
            if n<5:continue
            # Recover approximate left edge by checking the same dark backing below title.
            tex=mask[:,x+2:r-2].mean(1)>.75;tex[:20]=False;tex[322:]=False
            tex=nd.binary_closing(tex,structure=np.ones(5));d=np.diff(np.r_[False,tex,False].astype(np.int8))
            for t,b in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)):
                if b-t<14:continue
                l=x;span=r-x
                for a0 in range(max(5,x-45),x):
                    under=lum[min(355,t+12):min(360,t+24),a0:x]
                    if under.size and (under<threshold+12).mean()>=.58:l=a0;break
                width=r-l
                if not(70<=width<=318):continue
                # Only header-sized vertical extent; no extrapolation to bottom.
                end=min(359,t+max(24,min(72,int(.38*width))))
                if end-t<22:continue
                p=lum[t:end,l:r];rightpart=p[:,max(3,int(.28*width)):]
                if (rightpart<threshold+15).mean()<.45 or (rightpart>90).mean()<.012:continue
                ch=sat[t:end,l:min(r,l+max(14,int(.30*width)))]
                if (ch>38).mean()<.06:continue
                score=float((rightpart<threshold+15).mean()+.45*min(1,(ch>38).mean()*3))
                candidates.append((score,l,t,r,end))
    out=[];seen=[]
    def iou(a,b):q=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return q/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-q)
    for score,l,t,r,b in sorted(candidates,reverse=True):
        bb=[l,t,r,b]
        if any(iou(bb,z)>.5 for z in seen):continue
        orig=[round(v*(w/640 if i%2==0 else h/360)) for i,v in enumerate(bb)]
        # Header detector sees visible upper region only; footer inference intentionally absent.
        crop=im.crop(orig).convert('RGB'); cw,ch=crop.size
        # Blank padding is a processing convenience to permit the header search to inspect all visible upper pixels; never an inferred full panel.
        padded=Image.new('RGB',(cw,max(ch*3,60)),(10,14,16));padded.paste(crop,(0,0));ad=region(padded,[0,0,padded.width,padded.height])['header']
        if ad:
            for key in ['icon_bbox_candidate','single_line_bbox_candidate']:
                q=ad[key];ad[key]=[orig[0]+q[0],orig[1]+q[1],orig[0]+min(cw,q[2]),orig[1]+min(ch,q[3])]
                if not(ad[key][2]>ad[key][0] and ad[key][3]>ad[key][1]):ad=None;break
        if not ad:continue
        seen.append(bb);out.append(dict(visible_upper_bbox_candidate=orig,icon_bbox_candidate=ad['icon_bbox_candidate'],single_line_bbox_candidate=ad['single_line_bbox_candidate'],canonical_item_id=None,full_panel_known=False,owner=None,semantic_status='unreviewed_candidate'))
        if len(out)>=cap:break
    return out
