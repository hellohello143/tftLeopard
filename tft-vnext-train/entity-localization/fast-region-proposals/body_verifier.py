"""Synthetic-only body verifier for existing marker-generated regions."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
def features(im,boxes):
    out=[];W,H=im.size
    for box in boxes:
        x,y,u,v=np.asarray(box,float);w=max(2,u-x);h=max(2,v-y)
        # Normalize an extended crop. A small boundary ring provides local
        # context but never the board coordinates, HUD layout or a unit name.
        xx,yy=max(0,int(x-w*.18)),max(0,int(y-h*.15));uu,vv=min(W,int(u+w*.18)),min(H,int(v+h*.15))
        if uu<=xx or vv<=yy:raise ValueError("empty ROI")
        ar=np.asarray(im.crop((xx,yy,uu,vv)).resize((24,32),Image.Resampling.BILINEAR),np.float32)/255
        lum=ar@np.array([.299,.587,.114],np.float32); sat=ar.max(2)-ar.min(2)
        gy,gx=np.gradient(lum);mag=np.hypot(gx,gy);theta=np.mod(np.arctan2(gy,gx),np.pi)
        ring=np.r_[lum[:4].ravel(),lum[-4:].ravel(),lum[4:-4,:4].ravel(),lum[4:-4,-4:].ravel()]
        desc=[w/h,h/H,w/W,lum.std(),sat.mean(),sat.std(),ring.std(),mag.mean(),(mag>.06).mean()]
        for a in [lum-ring.mean(),sat,mag,np.abs(gx),np.abs(gy)]:
            desc.extend(a.reshape(4,8,3,8).mean((1,3)).ravel())
        for k in range(6):desc.append(float(mag[(theta>=k*np.pi/6)&(theta<(k+1)*np.pi/6)].sum())/(float(mag.sum())+1e-6))
        out.append(desc)
    return np.asarray(out,np.float32).reshape(len(boxes),75)
def filter_markers(im,markers,artifact):
    if not markers:return []
    feat=features(im,[m['estimated_body_xyxy'] for m in markers])
    scores=artifact['classifier'].predict_proba(feat)[:,1]
    return [m for m,score in zip(markers,scores) if score>=artifact['keep_threshold']]
