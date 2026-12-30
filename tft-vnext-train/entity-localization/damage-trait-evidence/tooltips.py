"""Potential left/center tooltip panels, item cards, and bounded text/icon opportunities.
No owner, canonical item, trait, selected card or awarded state."""
import numpy as np
from scipy import ndimage as nd
from PIL import Image
from collections import Counter
def locate(im):
    w,h=im.size
    if w<480 or h<270 or abs(w/h-16/9)>.06:return []
    a=np.asarray(im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)).astype(np.float32)
    lum=.3*a[:,:,0]+.6*a[:,:,1]+.1*a[:,:,2];all=[]
    for val in (18,28,43):
        mask=nd.binary_closing(lum<val,structure=np.ones((1,11)))
        spans=Counter()
        for y in range(28,318):
            d=np.diff(np.r_[False,mask[y],False].astype(np.int8))
            for l,r in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)):
                if 70<=r-l<=318 and 4<=l<=520 and r<638:spans[(round(l/3)*3,round(r/3)*3)]+=1
        for (l,r),n in spans.most_common(70):
            if n<7:continue
            va=(mask[:,l+2:r-2].mean(1)>.78);va[:24]=False;va[321:]=False
            va=nd.binary_closing(va,structure=np.ones(9));d=np.diff(np.r_[False,va,False].astype(np.int8))
            for t,b in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)):
                bw,bh=r-l,b-t
                if not(35<=bh<=235 and .35<=bw/bh<=5.4):continue
                p=lum[t:b,l:r];dark=float((p<val).mean());white=float((p[4:-4,4:-4]>90).mean())
                if dark<.66 or not .006<white<.30:continue
                edge=np.r_[p[:4,:].ravel(),p[-4:,:].ravel(),p[:,:4].ravel(),p[:,-4:].ravel()]
                if (edge<val+15).mean()<.67:continue
                all.append((dark+min(0.2,white),l,t,r,b))
    out=[];seen=[]
    def iou(x,y):
        l,t,r,b=x;L,T,R,B=y;s=max(0,min(r,R)-max(l,L))*max(0,min(b,B)-max(t,T));return s/max(1,(r-l)*(b-t)+(R-L)*(B-T)-s)
    def scale(bb):return [round(v*(w/640 if i%2==0 else h/360)) for i,v in enumerate(bb)]
    for score,l,t,r,b in sorted(all,reverse=True):
        if any(iou([l,t,r,b],u)>.70 for u in seen):continue
        seen.append([l,t,r,b]);bw=r-l;bh=b-t
        s=min(29,max(15,bw*.15));title_y=t+min(16,max(9,bh*.12))
        out.append(dict(panel_bbox_xyxy=scale([l,t,r,b]),header_bbox_candidate=scale([l+4,t+3,r-4,min(b,t+26)]),icon_bbox_candidate=scale([l+4,t+4,l+4+s,min(b,t+4+s)]),title_bbox_candidate=scale([l+6+s,t+4,r-4,min(b,title_y+8)]),footer_text_region=scale([l+4,max(t,b-22),r-4,b-3]),body_text_region=scale([l+5,min(b,t+29),r-4,max(t,b-5)]),candidate_type='unknown_text_panel',canonical_trait_id=None,canonical_item_id=None,holder=None,rank=None))
        if len(out)>=8:break
    return out

def armory_icons(im):
    # Repeated compact square gold/colored rim regions in the lower game area.
    w,h=im.size
    if w<480 or abs(w/h-16/9)>.06:return []
    a=np.asarray(im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)).astype(np.float32);r,g,b=a.transpose(2,0,1)
    gold=(r>96)&(g>77)&(r-b>23)&(g-b>14)
    z=nd.binary_closing(gold,structure=np.ones((3,3)));lab,n=nd.label(z)
    sq=[]
    for sl in nd.find_objects(lab):
        if not sl:continue
        y,x=sl;bw=x.stop-x.start;bh=y.stop-y.start
        if not(21<=bw<=75 and 21<=bh<=75 and .77<bw/bh<1.3):continue
        if not (90<x.start and x.stop<550 and 150<y.start and y.stop<335):continue
        pa=gold[sl];boundary=np.r_[pa[:3,:].ravel(),pa[-3:,:].ravel(),pa[:,:3].ravel(),pa[:,-3:].ravel()]
        if boundary.mean()<.32:continue
        sq.append([x.start,y.start,x.stop,y.stop])
    best=[]
    for row in sq:
        s=[v for v in sq if abs(v[1]-row[1])<=7 and abs((v[2]-v[0])-(row[2]-row[0]))<=9]
        if len(s)>len(best):best=s
    if not 2<=len(best)<=6:return []
    best.sort()
    return [dict(icon_bbox_candidate=[round(v*(w/640 if i%2==0 else h/360)) for i,v in enumerate(bb)],kind='repeated_item_icon_candidate',canonical_item_id=None,holder=None,selection=None) for bb in best]
