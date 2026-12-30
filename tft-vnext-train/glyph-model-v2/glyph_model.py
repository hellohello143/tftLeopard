"""Independent tiny-glyph OCR. No source ID or labels are input to predict_crop."""
from pathlib import Path
import re,math
import numpy as np
from PIL import Image
from scipy.ndimage import label, gaussian_filter
import joblib

ROOT=Path(__file__).resolve().parent
ALPHABET=list("0123456789-")+["!"] # ! is reject, not literal OCR output
GRAMMAR={"phase.round_raw":r"[1-9]-[1-9]","lobby.level":r"(?:[1-9]|10)","economy.gold":r"(?:0|[1-9][0-9]{0,2})"}
WEIGHTS=None

def luma(im):
    a=np.asarray(im.convert("RGB"),np.float32)
    return .299*a[:,:,0]+.587*a[:,:,1]+.114*a[:,:,2]

def normalized(a, inverse=False):
    x=np.asarray(a,np.float32)
    if inverse:x=255-x
    lo,hi=np.percentile(x,[20,98])
    return np.clip((x-lo)/max(hi-lo,10.),0,1).astype(np.float32)

def feature(x):
    """Aspect-preserving 20px content, 24x24 canvas + unsigned HOG + projections."""
    x=np.asarray(x,np.float32)
    if min(x.shape)<1:return np.zeros(24*24+4*4*8+48+2,dtype=np.float32)
    h,w=x.shape
    size=(max(1,int(round(w*20/max(h,w)))),max(1,int(round(h*20/max(h,w)))))
    z=np.asarray(Image.fromarray(np.uint8(np.clip(x,0,1)*255)).resize(size,Image.Resampling.BILINEAR),np.float32)/255
    v=np.zeros((24,24),np.float32); y=(24-size[1])//2; xx=(24-size[0])//2
    v[y:y+size[1],xx:xx+size[0]]=z
    gy,gx=np.gradient(v); mag=np.hypot(gx,gy); angle=(np.arctan2(gy,gx)%np.pi)*8/np.pi
    floor=np.floor(angle).astype(int)%8; frac=angle-np.floor(angle)
    hist=[]
    for yy in range(0,24,6):
        for xxx in range(0,24,6):
            i=floor[yy:yy+6,xxx:xxx+6].ravel(); m=mag[yy:yy+6,xxx:xxx+6].ravel(); f=frac[yy:yy+6,xxx:xxx+6].ravel()
            b=np.bincount(i,weights=m*(1-f),minlength=8)+np.bincount((i+1)%8,weights=m*f,minlength=8)
            b=b/(np.linalg.norm(b)+1e-4);hist.extend(b)
    return np.r_[v.ravel(),hist,v.mean(axis=0),v.mean(axis=1),np.clip(np.log(max(w,1)/max(h,1)),-2,2)/2.,v.mean()].astype(np.float32)

def prep(im):
    # Contrast is computed at source pixel resolution, then safely upscaled.
    a=luma(im); h,w=a.shape
    if h<4 or w<3:return None
    contrast=float(np.percentile(a,98)-np.percentile(a,20))
    if contrast<13.:return None
    soft=normalized(a)
    up=np.asarray(Image.fromarray(np.uint8(soft*255)).resize((w*4,h*4),Image.Resampling.BICUBIC),np.float32)/255.
    return up

def _runs(b):
    q=np.flatnonzero(np.diff(np.r_[False,b,False].astype(np.int8)))
    return list(zip(q[::2],q[1::2]))

THRESHOLDS=(.43,.52,.61,.70,.79)

def proposals(im, field):
    """Return independent binarization proposals (same source pixels, not independent evidence)."""
    s=prep(im)
    if s is None:return []
    H,W=s.shape
    options=[]
    for t in THRESHOLDS:
        mask=s>=t
        labs,N=label(mask)
        good=np.zeros_like(mask)
        for k in range(1,N+1):
            yy,xx=np.nonzero(labs==k)
            if len(yy)<5:continue
            hh=yy.max()-yy.min()+1; ww=xx.max()-xx.min()+1
            # Exclude very broad horizontal HUD bars and huge solid background components.
            if hh>H*.86 or ww>W*.88:continue
            if hh<4 or ww<3:continue
            good[yy,xx]=True
        yy,xx=np.nonzero(good)
        if not len(yy):continue
        # choose row-band with strongest text evidence rather than bars at ROI edge
        row_s=good.sum(1).astype(float)
        row_s=gaussian_filter(row_s,2)
        ypk=int(np.argmax(row_s)); rad=max(8,round(H*.30))
        band=(max(0,ypk-rad),min(H,ypk+rad+1))
        good[:band[0]]=False;good[band[1]:]=False
        runs=_runs(good.sum(0)>0)
        if not runs:continue
        boxes=[]
        for x1,x2 in runs:
            yc,xc=np.nonzero(good[:,x1:x2])
            if len(yc)<5:continue
            y1,y2=int(yc.min()),int(yc.max()+1)
            if y2-y1<4:continue
            boxes.append((int(x1),y1,int(x2),y2))
        if not boxes:continue
        # Geometric segmentation proposals; include one x-valley split for wide connected glyphs.
        candidates=[boxes]
        for i,(x1,y1,x2,y2) in enumerate(boxes):
            ww,hh=x2-x1,y2-y1
            if ww<max(12,hh*.92) or len(boxes)>=3:continue
            if field=="phase.round_raw" and ww/hh>1.4 and hh<H*.25:continue
            local=good[y1:y2,x1:x2].sum(axis=0)
            lo,hi=int(ww*.25),int(ww*.75)
            if hi<=lo:continue
            split=lo+int(np.argmin(local[lo:hi]))
            if local[split]>max(1.5,hh*.33):continue
            pieces=[]
            for a,b in [(x1,x1+split),(x1+split,x2)]:
                yy2,_=np.nonzero(good[:,a:b])
                if len(yy2)<5:break
                pieces.append((a,int(yy2.min()),b,int(yy2.max()+1)))
            if len(pieces)==2:candidates.append(boxes[:i]+pieces+boxes[i+1:])
        for bb in candidates:
            if not (1<=len(bb)<=3):continue
            # A stage number needs three actual segmented classes; no inserted separator.
            if field=="phase.round_raw" and len(bb)!=3:continue
            if field=="lobby.level" and len(bb)>2:continue
            feats=[]
            for x1,y1,x2,y2 in bb:
                x1,x2=max(0,x1-1),min(W,x2+1);y1,y2=max(0,y1-1),min(H,y2+1)
                feats.append(feature(s[y1:y2,x1:x2]))
            options.append((t,bb,feats))
    return options

def whole_feature(im):
    ss=prep(im)
    if ss is None:return np.r_[feature(np.zeros((8,8))),np.zeros(4,dtype=np.float32)]
    mask=ss>.5; yy,xx=np.nonzero(mask)
    if not len(yy):return np.r_[feature(ss),np.zeros(4,dtype=np.float32)]
    b=ss[max(0,yy.min()-1):min(ss.shape[0],yy.max()+2),max(0,xx.min()-1):min(ss.shape[1],xx.max()+2)]
    # Geometry retains aspect and normalized foreground support, plus broad column-group counts.
    runs=_runs(mask.sum(0)>0)
    geom=np.array([len(runs)/5,min(1,(xx.max()-xx.min()+1)/max(1,ss.shape[1])),min(1,(yy.max()-yy.min()+1)/max(1,ss.shape[0])),mask.mean()],np.float32)
    return np.r_[feature(b),geom]

def _load():
    global WEIGHTS
    if WEIGHTS is None:WEIGHTS=joblib.load(ROOT/"weights.joblib")
    return WEIGHTS

def infer_raw(im,field,weights=None):
    if field not in GRAMMAR:return {"value":None,"score":None,"reason":"unsupported_field"}
    w=weights if weights is not None else _load()
    opts=proposals(im,field)
    if not opts:return {"value":None,"score":None,"reason":"no_plausible_segmentation","alternatives":[]}
    feat=np.stack([f for _,_,ff in opts for f in ff])
    linear=w["classifier"].decision_function(feat)
    if "mlp" in w:
        mlp_logits=np.log(np.clip(w["mlp"].predict_proba(feat),1e-8,1))
        logits=np.c_[linear,mlp_logits]
    else:logits=linear
    probs=w["calibrator"].predict_proba(logits)
    classes=np.asarray(w["calibrator"].classes_)
    groups={}
    at=0
    for t,bb,ff in opts:
        pr=probs[at:at+len(ff)];at+=len(ff)
        ix=pr.argmax(1);text="".join(classes[ix]);mins=float(pr.max(1).min())
        # A reject output at any position suppresses the sequence rather than filling a character.
        if "!" in text or not re.fullmatch(GRAMMAR[field],text):continue
        groups.setdefault(text,{}).setdefault(t,0.)
        groups[text][t]=max(groups[text][t],mins)
    alts=[]
    lp=None
    if "length_heads" in w and field in w["length_heads"]:
        head=w["length_heads"][field]
        lp=dict(zip(head.classes_,head.predict_proba(whole_feature(im)[None,:])[0]))
    for text,votes in groups.items():
        n=len(votes);raw=float(np.median(list(votes.values())))*(0.65+0.35*n/len(THRESHOLDS))
        lengthp=float(lp.get(len(text),0.0)) if lp is not None else 1.0
        # A separately learned length/visibility head can veto partial-digit hypotheses.
        if lp is not None:
            if lp.get(0,0.0)>.50 or lengthp<.30:continue
            raw*=math.sqrt(lengthp)
        alts.append({"text":text,"score":raw,"length_probability":lengthp,"votes":n,"minprob_median":float(np.median(list(votes.values())))})
    alts.sort(key=lambda x:(-x["score"],-x["votes"],x["text"]))
    if not alts:return {"value":None,"score":None,"reason":"all_invalid_or_rejected","alternatives":[]}
    best=alts[0]
    # If competing characters can explain the crop, do not pick one merely because field grammar agrees.
    if best["votes"]<2:return {"value":None,"score":best["score"],"reason":"no_threshold_stability","alternatives":alts[:5]}
    if len(alts)>1 and best["score"]-alts[1]["score"]<.12:return {"value":None,"score":best["score"],"reason":"ambiguous_sequence","alternatives":alts[:5]}
    text=best["text"];value=text if field=="phase.round_raw" else int(text)
    return {"value":value,"score":best["score"],"reason":None,"alternatives":alts[:5]}

def predict_crop(crop,field):
    """Value is typed; raw score is synthetic calibrated ranking, NOT real-world confidence."""
    w=_load()
    d=infer_raw(crop,field,w)
    if d["value"] is not None and (d["score"] is None or d["score"]<w["thresholds"].get(field,float("inf"))):
        d={**d,"value":None,"reason":"below_synthetic_calibrated_acceptance_threshold"}
    return d
