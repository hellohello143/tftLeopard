"""Historical-square HUD candidate localizer. Requires an explicit source viewport
for non-square inputs; it is not an automatic letterbox detector or universal TFT model.
Private train-only models contain learned parameters but no stored source crops.
"""
import io,json,math,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

FIELDS=('phase.round_raw','lobby.level','economy.gold')
SIZE=640

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def map_box(box,viewport):
    a,b,c,d=viewport
    return [round(a+box[0]*(c-a)/SIZE),round(b+box[1]*(d-b)/SIZE),round(a+box[2]*(c-a)/SIZE),round(b+box[3]*(d-b)/SIZE)]

def normalized(image, viewport=None):
    if viewport is None:
        if image.width!=image.height:raise ValueError('non-square image requires validated explicit viewport')
        viewport=(0,0,*image.size)
    if len(viewport)!=4 or not all(isinstance(v,int) for v in viewport): raise ValueError('viewport must be 4 integer coordinates')
    a,b,c,d=viewport
    if not(0<=a<c<=image.width and 0<=b<d<=image.height):raise ValueError('invalid viewport')
    if min(c-a,d-b)<320:raise ValueError('viewport below conservative resolution gate')
    if not .95 <= (c-a)/(d-b)<=1.05:raise ValueError('only historical approximately square viewport supported')
    return image.convert('RGB').crop(viewport).resize((SIZE,SIZE),Image.Resampling.BILINEAR),viewport

def pool(im,box,shape):
    w,h=shape
    x=np.asarray(im.crop(tuple(box)).resize((w*3,h*3),Image.Resampling.BILINEAR),np.float32)/255
    lum=x@np.array([.299,.587,.114],np.float32); sat=x.max(2)-x.min(2)
    dx=np.abs(np.diff(lum,axis=1,prepend=lum[:,:1]));dy=np.abs(np.diff(lum,axis=0,prepend=lum[:1,:]))
    z=[]
    for a in [lum,sat,dx,dy]:
        z.extend([a.reshape(h,3,w,3).mean((1,3)).ravel(),a.reshape(h,3,w,3).max((1,3)).ravel(),np.array([a.mean(),a.std(),np.quantile(a,.9)])])
    return np.concatenate(z)

def expand(box,sx,sy):
    a,b,c,d=box;cx=(a+c)/2;cy=(b+d)/2;w=(c-a)*sx;h=(d-b)*sy
    return [max(0,round(cx-w/2)),max(0,round(cy-h/2)),min(SIZE,round(cx+w/2)),min(SIZE,round(cy+h/2))]

def features(im,field,box):
    # Stage rank uses text morphology and adjacent panel context, not the string value.
    # Bottom visibility additionally uses broader shop band; no source identity or date.
    z=[pool(im,box,(6,4)),pool(im,expand(box,2.0,1.8),(8,5))]
    if field!='phase.round_raw':
        z.extend([pool(im,(70,499,570,580),(12,5)),pool(im,(70,490,570,639),(12,6))])
    return np.concatenate(z).astype(np.float32)

def augment(im):
    yield im
    yield im.resize((480,480),Image.Resampling.LANCZOS).resize((640,640),Image.Resampling.BILINEAR)
    buf=io.BytesIO();im.save(buf,format='JPEG',quality=60);buf.seek(0);yield Image.open(buf).convert('RGB')

def read_frames(rows,root):
    names=sorted({r['local_name'] for r in rows})
    for name in names:
        rr=[r for r in rows if r['local_name']==name]
        p=Path(root)/name
        digest=sha(p)
        if len(rr)!=3 or {r['field'] for r in rr}!=set(FIELDS) or any(r['source_sha256']!=digest for r in rr):raise ValueError('bad source binding')
        im=Image.open(p).convert('RGB')
        if im.size!=(640,640):raise ValueError('unexpected train geometry')
        yield name,im,rr,digest

def train(rows,root):
    # Training interface actively drops value and manual_ground_truth.
    rows=[{k:r[k] for k in ('local_name','field','source_sha256','roi_xyxy','visibility')} for r in rows]
    boxes={f:sorted({tuple(r['roi_xyxy']) for r in rows if r['field']==f and r['visibility']=='readable'}) for f in FIELDS}
    x={f:[] for f in FIELDS};y={f:[] for f in FIELDS}
    for name,im,rr,digest in read_frames(rows,root):
        for variant in augment(im):
            for r in rr:
                f=r['field']
                for b in boxes[f]:
                    x[f].append(features(variant,f,b));y[f].append(int(r['visibility']=='readable' and tuple(r['roi_xyxy'])==b))
    clf={}
    for f in FIELDS:
        model=make_pipeline(StandardScaler(),LogisticRegression(C=.08,class_weight='balanced',max_iter=400,random_state=19))
        model.fit(np.stack(x[f]),np.array(y[f]));clf[f]=model
    return {'version':'historical-hud-r1','boxes':boxes,'clf':clf,'thresholds':{f:0.5 for f in FIELDS}}

def raw_candidates(model,image,viewport=None):
    im,viewport=normalized(image,viewport)
    out={}
    for f in FIELDS:
        boxes=model['boxes'][f]; x=np.stack([features(im,f,b) for b in boxes]); scores=model['clf'][f].predict_proba(x)[:,1];idx=int(np.argmax(scores))
        score=float(scores[idx]);b=boxes[idx];accepted=score>=model['thresholds'][f]
        out[f]={'roi':map_box(b,viewport) if accepted else None,'diagnostic_roi':map_box(b,viewport),'canonical_roi':list(b),'score':score,'reason':'candidate_only' if accepted else 'withheld','threshold':model['thresholds'][f],'accepted_game_state':None,'candidate_scores':[{'canonical_roi':list(k),'score':float(v)} for k,v in zip(boxes,scores)]}
    return out

def predict(model,image,viewport=None):
    try:return raw_candidates(model,image,viewport)
    except ValueError as e:return {f:{'roi':None,'diagnostic_roi':None,'canonical_roi':None,'score':None,'reason':str(e),'accepted_game_state':None} for f in FIELDS}

def iou(a,b):
    if a is None or b is None:return 0.
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));i=x*y
    ua=max(0,a[2]-a[0])*max(0,a[3]-a[1])+max(0,b[2]-b[0])*max(0,b[3]-b[1])-i
    return i/ua if ua else 0.
