"""Private old-development glyph domain templates for tiny stage digits.
No future/scored holdouts. Real-derived features are not public release data.
Templates use old manual complete stage ROIs only; development leave-image-out
is diagnostic, not independent creator/match generalization.
"""
from __future__ import annotations
import io,collections,json,hashlib,math,os
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from scipy.ndimage import label,find_objects
from lowras_digit_synthetic import feat
from eval_stage_crosscheck import datasets
from eval_lowres_dev import down
from lowras_stage_digit_probe import split
import lowres_source_predictor as v2
P=Path(__file__).resolve().parent
BANK=P/'private/lowras-olddev-stage-digit-bank.npz'

def extract_native(im,b):
    c=im.crop(b);a=np.asarray(c.convert('L'),np.float32)/255;h,w=a.shape;lo,hi=np.quantile(a,[.1,.95]);sets=[]
    for q in (.42,.55,.65):
        m=a>=lo+q*(hi-lo);z,_=label(m,structure=np.ones((3,3),np.uint8));ds=[]
        for sl in find_objects(z):
            if sl is None:continue
            y,x=sl;ww=x.stop-x.start;hh=y.stop-y.start;cx=(x.start+x.stop)/2;cy=(y.start+y.stop)/2
            if 1<=ww<=9 and 1<=hh<=4 and .28*w<=cx<=.72*w and .22*h<=cy<=.8*h:ds.append((x.start,x.stop))
        sets.append(ds)
    matches=[q for aa in sets for q in aa];
    if not matches:return None
    l=int(round(float(np.median([x for x,_ in matches]))));r=int(round(float(np.median([x for _,x in matches]))));agree=sum(any(abs(q[0]-l)<=2 and abs(q[1]-r)<=2 for q in aa) for aa in sets)
    if agree<2 or l<5 or w-r<5:return None
    return c.crop((0,0,l,h)),c.crop((r,0,w,h))

def aug(im,rng):
    c=im.convert('L');a=np.asarray(c,np.float32);lo,hi=np.quantile(a,[.1,.95]);
    # Preserve prior source glyph shape; random low source scale/codec and
    # antialias with no new character strokes or learned shape fitting.
    h=int(rng.integers(5,10));w=max(2,round(h*c.width/c.height*rng.uniform(.78,1.22)));c=c.resize((w,h),Image.Resampling.LANCZOS if rng.random()<.7 else Image.Resampling.BILINEAR);a=np.asarray(c,np.float32);gain=rng.uniform(.75,1.18);offset=rng.uniform(-9,9);a=np.clip((a-lo)*gain+lo+offset+rng.normal(0,rng.uniform(.3,5),a.shape),0,255);c=Image.fromarray(np.rint(a).astype(np.uint8));padx=int(rng.integers(0,2));pady=int(rng.integers(0,2));res=Image.new('L',(w+2*padx,h+2*pady),int(np.clip(lo+offset,0,255)));res.paste(c,(padx,pady))
    if rng.random()<.35:res=res.filter(ImageFilter.GaussianBlur(float(rng.uniform(.1,.45))))
    if rng.random()<.55:
        b=io.BytesIO();res.save(b,'JPEG',quality=int(rng.integers(48,96)));b.seek(0)
        with Image.open(b) as q:res=q.copy().convert('L')
    return res

def normalized(im):
    a=feat(im);return a/max(1e-8,float(np.linalg.norm(a)))

class DomainReader:
    def __init__(self,path=BANK):
        z=np.load(path,allow_pickle=False);self.x=z['features'];self.y=z['digits'];self.groups=z['groups']
    def read(self,im,exclude=None,threshold=.92,margin=.012):
        x=normalized(im);sim=self.x@x;keep=np.ones(len(sim),dtype=bool) if exclude is None else self.groups!=exclude;scores=[]
        for labelval in np.unique(self.y):
            v=sim[keep&(self.y==labelval)];
            if not len(v):continue
            # Average best 3 same-class template matches; one lucky variant
            # cannot alone dominate against the next known source digit.
            top=min(3,len(v));score=float(np.partition(v,-top)[-top:].mean());scores.append((score,int(labelval)))
        if not scores:return None,0.,0.
        scores.sort(reverse=True);s,k=scores[0];other=scores[1][0] if len(scores)>1 else 0.;return (k if s>=threshold and s-other>=margin else None),s,s-other

def build():
    rng=np.random.default_rng(8172);X=[];Y=[];G=[];cnt={};n=0
    for group,rows in datasets().items():
        for im,r in rows:
            if r['status']!='agreed_readable':continue
            q=extract_native(im,r['rater1_tight_roi_xyxy'])
            if q is None:continue
            src=r['source_sha256'];n+=1
            a,b=r['reference_value'].split('-')
            for crop,y in zip(q,[int(a),int(b)]):
                cnt[y]=cnt.get(y,0)+1
                for i in range(96):X.append(normalized(aug(crop,rng)));Y.append(y);G.append(src)
    np.savez_compressed(BANK,features=np.asarray(X,np.float32),digits=np.asarray(Y,np.int8),groups=np.asarray(G,dtype='U64'));os.chmod(BANK,0o600)
    return dict(source_stage_count=n,base_glyph_count=dict(cnt),augmented_variants=len(Y),weight_sha256=hashlib.sha256(BANK.read_bytes()).hexdigest())

def pairs(crop,reader,exclude=None,threshold=.92,margin=.012):
    out=[]
    for l,r,L,R in split(crop):
        readings=[reader.read(crop.crop(q),exclude,threshold,margin) for q in (l,r,L,R)];a,b,A,B=readings
        v=f'{a[0]}-{b[0]}' if a[0] is not None and b[0] is not None and a[0]==A[0] and b[0]==B[0] else None
        out.append((v,readings))
    return out

def dev_eval(info):
    reader=DomainReader();out=collections.defaultdict(collections.Counter)
    for group,rows in datasets().items():
        for im,r in rows:
            if r['status']!='agreed_readable':continue
            ref=r['reference_value'];q=v2.original_box(r['rater1_tight_roi_xyxy']);src=r['source_sha256']
            for typ,jpeg in [('plain',False),('jpeg73',True)]:
                crop=down(im,jpeg).crop(q)
                for threshold,margin in [(.90,.008),(.92,.012),(.94,.016),(.96,.02)]:
                    vs={v for v,_ in pairs(crop,reader,src,threshold,margin) if v is not None};v=next(iter(vs)) if len(vs)==1 else None;out[group,typ,f'{threshold}/{margin}']['correct' if v==ref else 'abstain' if v is None else 'wrong']+=1
    return dict(scope='Private real-derived template glyphs from prior designated source development/staged stage crops. Held-out per-image exclusion, not independent creator/match and not unseen prospective sources. Local manually provided crop; no automatic full-frame claim. Augments correlated, missing digit labels not guessed.',bank=info,leave_one_old_image_out={'/'.join(k):dict(v) for k,v in out.items()})
if __name__=='__main__':print(json.dumps(dev_eval(build()),indent=2))
