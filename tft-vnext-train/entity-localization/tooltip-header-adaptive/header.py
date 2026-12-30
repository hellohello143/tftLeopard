"""Adaptive local icon/text geometry from candidate panel; names remain unadmitted."""
import numpy as np
from PIL import Image,ImageOps
from scipy import ndimage as nd
def _bbox_of(mask):
    if not mask.any():return None
    y,x=np.nonzero(mask);return int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)
def region(im,outer):
    x0,y0,x1,y1=[int(x) for x in outer];w=x1-x0;h=y1-y0
    if w<65 or h<38:return {'header':None,'footer':None}
    ar=np.asarray(im.crop(outer).convert('RGB')).astype(np.float32);l=ar.mean(2);s=ar.max(2)-ar.min(2);g=np.abs(np.diff(l,axis=0,prepend=l[:1]))+np.abs(np.diff(l,axis=1,prepend=l[:,:1]))
    activity=np.clip(g/50,0,1)+.6*np.clip(s/70,0,1)+.35*(l>85)
    def locate_segment(ylo,yhi):
        # Unknown first element may be an item or portrait: search square foreground support
        hi=min(yhi,h);xx=min(int(.36*w),int(h*.52));search=activity[ylo:hi,:xx]
        if search.shape[0]<8 or search.shape[1]<8:return None
        cand=[];limit=max(8,min(int(w*.28),int(h*.48),hi-ylo-2))
        lo=max(8,round(limit*.42))
        for side in np.linspace(lo,limit,8,dtype=int):
            bank=nd.uniform_filter(activity,size=(side,side),mode='constant')
            for cy in range(ylo+side//2,min(hi-side//2,ylo+int(h*.35))+1,max(2,side//6)):
                for cx in range(max(4,side//2),min(xx-side//2,side+5)+1,max(2,side//6)):
                    q=float(bank[cy,cx])
                    if q<.18:continue
                    b=[cx-side//2,cy-side//2,cx-side//2+side,cy-side//2+side];ch=s[b[1]:b[3],b[0]:b[2]];colored=float((ch>32).mean());
                    if colored<(.13 if ylo>0 else .06):continue
                    cand.append((q*min(1,side/(limit*.66))+.25*min(1,colored),b))
        if not cand:return None
        _,box=max(cand,key=lambda q:q[0]);l0,t,r,b=box
        # Dilate to catch border and full-size silhouette, never infer actual icon identity.
        pad=max(2,round((r-l0)*.20));l0=max(0,l0-pad);t=max(ylo,t-pad);r=min(xx,r+pad);b=min(hi,b+pad)
        tx=max(r+2,round(.18*w));ty=max(ylo,t-3);tb=min(hi,b+4)
        if tx>=w-9:return None
        lum=l[ty:tb,tx:w-3];wh=(lum>92)&((s[ty:tb,tx:w-3]<85)|(lum>170))
        counts=wh.mean(1);active=counts>.025;delta=np.diff(np.r_[False,active,False].astype(np.int8));runs=[(a,b) for a,b in zip(np.flatnonzero(delta==1),np.flatnonzero(delta==-1)) if 2<=b-a<=max(6,int((tb-ty)*.65))]
        if not runs:return None
        top,bot=max(runs,key=lambda p:float(counts[p[0]:p[1]].sum()))
        text=[tx,max(ty,ty+top-2),w-3,min(tb,ty+bot+3)]
        q=lambda bb:[int(bb[0]+x0),int(bb[1]+y0),int(bb[2]+x0),int(bb[3]+y0)]
        return dict(icon_bbox_candidate=q([l0,t,r,b]),single_line_bbox_candidate=q(text),identity=None,role='unknown_text_and_icon')
    # Header always at top; bottom icon+line only a separate candidate, not a real owner.
    return {'header':locate_segment(0,max(14,int(.40*h))),'footer':locate_segment(round(h*.65),h)}
def read(im,bb,reader):
    if reader is None or bb is None:return None
    crop=im.crop(bb);base=reader.read(crop);contrast=reader.read(ImageOps.autocontrast(ImageOps.grayscale(crop)).convert('RGB'))
    if min(base[1],contrast[1])<.90:return None
    a,b=base[0].strip(),contrast[0].strip()
    return a if len(a)>1 and a.casefold()==b.casefold() else None
