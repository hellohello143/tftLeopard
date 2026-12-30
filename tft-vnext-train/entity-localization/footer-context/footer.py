"""Potential labeled footer after separator in supplied panel crop. Role remains unknown."""
import numpy as np
from scipy import ndimage as nd
from PIL import Image,ImageOps
def locate(im,outer):
    L,T,R,B=[int(x) for x in outer];w=R-L;h=B-T
    if not (w>=95 and h>=55):return None
    pix=np.asarray(im.crop((L,T,R,B)).convert('RGB')).astype(np.float32)
    lum=pix.mean(2);sat=pix.max(2)-pix.min(2);ed=np.abs(np.diff(lum,axis=0,prepend=lum[:1]))+np.abs(np.diff(lum,axis=1,prepend=lum[:,:1]))
    # Search lower panel for a horizontal delimiter level, not generic body text.
    dy=np.abs(np.diff(lum,axis=0,prepend=lum[:1]));section=dy[:,round(w*.08):round(w*.93)]
    votes=(section>5).mean(1);strg=section.mean(1)
    start=round(h*.52);stop=round(h*.88)
    choices=np.flatnonzero((votes[start:stop]>.52)&(strg[start:stop]>6))+start
    choices=sorted(choices,key=lambda y:float(votes[y]*strg[y]),reverse=True)
    for y in choices[:8]:
        tail=h-y
        if not (12<=tail<=max(70,h*.42)):continue
        low=y+2;high=h-2
        max_width=min(round(w*.27),tail+4)
        left_r=round(w*.03);patch=(sat[low:high,left_r:max_width]>34)&(lum[low:high,left_r:max_width]>34)
        if patch.size==0 or patch.mean()<.09:continue
        # Aggregate colored foreground and gradient to estimate icon's visible bounds.
        lab=nd.binary_closing(patch,structure=np.ones((3,3)));ys,xs=np.nonzero(lab)
        if not len(xs):continue
        a=max(0,int(xs.min())+left_r-3);c=min(max_width+3,int(xs.max())+left_r+4);b=max(low,int(ys.min())+low-3);d=min(high,int(ys.max())+low+4)
        if c-a<8 or d-b<8 or not .42<(c-a)/(d-b)<2.2:continue
        # Require exactly a readable-looking text band next to this icon and under separator.
        x0=c+2;x1=min(w-2,round(w*.97));y0=max(low,b-3);y1=min(high,d+3)
        if x1<=x0 or y1<=y0:continue
        tx=pix[y0:y1,x0:x1];white=(tx.min(2)>85)&(tx.max(2)-tx.min(2)<100)
        z=white.mean(1);on=z>.025;dlt=np.diff(np.r_[False,on,False].astype(np.int8));runs=[(i,j) for i,j in zip(np.flatnonzero(dlt==1),np.flatnonzero(dlt==-1)) if 2<=j-i<max(8,tail*.55)]
        if not runs:continue
        i,j=max(runs,key=lambda q:float(z[q[0]:q[1]].sum()));cols=np.nonzero(white[i:j].any(0))[0]
        if not len(cols):continue
        # Prevent joining extreme farther-away textual counters, but keep exact visible text span.
        gaps=np.flatnonzero(np.diff(cols)>max(8,tail//3))
        if len(gaps):cols=cols[:gaps[0]+1]
        if len(cols)<5:continue
        trans=lambda box:[int(box[0]+L),int(box[1]+T),int(box[2]+L),int(box[3]+T)]
        return dict(separator_y_px=int(y+T),icon_bbox_candidate=trans([a,b,c,d]),literal_bbox_candidate=trans([max(x0,x0+int(cols.min())-2),max(y0,y0+i-2),min(x1,x0+int(cols.max())+3),min(y1,y0+j+3)]),relation='unknown_footer_context',owner=None,consumable_target=None,world_body=None,state_write=False)
    return None
def read(im,b,reader):
    if b is None or reader is None:return None
    crop=im.crop(b);a=reader.read(crop);c=reader.read(ImageOps.autocontrast(ImageOps.grayscale(crop)).convert('RGB'))
    return a[0].strip() if min(a[1],c[1])>=.90 and a[0].strip()==c[0].strip() and len(a[0].strip())>=2 else None
