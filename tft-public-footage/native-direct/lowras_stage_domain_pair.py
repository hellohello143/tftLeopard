"""Prior-source-derived complete stage-pair template experiment, private bank.
No fresh holdout labels or pixels. Source-disjoint-by-image old diagnostic only.
"""
from __future__ import annotations
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import collections,hashlib,io,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from lowras_stage_domain_templates import extract_native
from eval_stage_crosscheck import datasets
from eval_lowres_dev import down
from lowres_stage_track_candidate import dash_evidence
from lowres_source_predictor import original_box
P=Path(__file__).resolve().parent;BANK=P/'private/lowras-olddev-stage-pair-bank.npz'

def mask_crop(im):
    a=np.asarray(im.convert('L'),np.float32);lo,hi=np.quantile(a,[.10,.95]);return np.clip((a-lo)/max(24,float(hi-lo)),0,1)

def shape(im):
    a=mask_crop(im);yy,xx=np.where(a>.34)
    if len(yy):a=a[max(0,yy.min()-1):min(a.shape[0],yy.max()+2),max(0,xx.min()-1):min(a.shape[1],xx.max()+2)]
    h,w=a.shape;s=min(32/max(1,w),15/max(1,h));z=Image.fromarray(np.rint(a*255).astype(np.uint8)).resize((max(1,round(w*s)),max(1,round(h*s))),Image.Resampling.BILINEAR);a=Image.new('L',(36,18));a.paste(z,((36-z.width)//2,(18-z.height)//2));q=np.asarray(a,np.float32)/255
    f=np.r_[q.flatten(),q.mean(0),q.mean(1),float(w/max(1,h))*.35].astype(np.float32);return f/max(1e-8,float(np.linalg.norm(f)))

def glyph(im):
    a=mask_crop(im);yy,xx=np.where(a>.32)
    if not len(yy):return None
    a=a[max(0,yy.min()-1):min(a.shape[0],yy.max()+2),max(0,xx.min()-1):min(a.shape[1],xx.max()+2)];return Image.fromarray(np.rint(a*255).astype(np.uint8))

def make_pair(left,right,rng):
    h=int(rng.integers(9,14));xs=[]
    for g in [left,right]:
        hh=max(6,h+int(rng.integers(-1,2)));ww=max(4,round(hh*g.width/g.height*rng.uniform(.82,1.15)));xs.append(g.resize((ww,hh),Image.Resampling.BILINEAR))
    A,B=xs;gap1=int(rng.integers(1,4));gap2=int(rng.integers(1,4));dw=int(rng.integers(3,6));dh=int(rng.integers(1,3));padx=int(rng.integers(1,3));pady=int(rng.integers(0,3));W=A.width+gap1+dw+gap2+B.width+2*padx;H=max(A.height,B.height)+pady+int(rng.integers(0,3))+2
    canvas=np.zeros((H,W),np.float32);aa=np.asarray(A,np.float32)/255;bb=np.asarray(B,np.float32)/255;ay=pady+(max(A.height,B.height)-A.height);by=pady+(max(A.height,B.height)-B.height);canvas[ay:ay+A.height,padx:padx+A.width]=aa;bx=padx+A.width+gap1+dw+gap2;canvas[by:by+B.height,bx:bx+B.width]=bb;d0=padx+A.width+gap1;dy=max(0,min(H-dh,pady+round(h*.52)+int(rng.integers(-1,2))));canvas[dy:dy+dh,d0:d0+dw]=rng.uniform(.65,1.)
    bg=float(rng.uniform(19,74));fg=float(rng.uniform(max(bg+40,120),243));arr=np.clip(bg+canvas*(fg-bg),0,255);im=Image.fromarray(np.rint(arr).astype(np.uint8));s=rng.uniform(.45,.63);im=im.resize((max(8,round(W*s)),max(5,round(H*s))),Image.Resampling.LANCZOS if rng.random()<.75 else Image.Resampling.BILINEAR);arr=np.asarray(im,np.float32)+rng.normal(0,rng.uniform(.3,6),np.asarray(im).shape);im=Image.fromarray(np.rint(np.clip(arr,0,255)).astype(np.uint8));
    if rng.random()<.25:im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.1,.4))))
    if rng.random()<.6:
        b=io.BytesIO();im.save(b,'JPEG',quality=int(rng.integers(48,96)));b.seek(0)
        with Image.open(b) as z:im=z.copy().convert('L')
    return im

def build():
    rng=np.random.default_rng(1557);g=collections.defaultdict(list)
    for k,rows in datasets().items():
        for im,r in rows:
            if r['status']!='agreed_readable':continue
            d=extract_native(im,r['rater1_tight_roi_xyxy'])
            if d is None:continue
            for c,y in zip(d,map(int,r['reference_value'].split('-'))):
                m=glyph(c)
                if m is not None:g[y].append((m,r['source_sha256']))
    X=[];Y=[];GA=[];GB=[]
    for a in sorted(g):
        for b in sorted(g):
            for j in range(160):
                l,h=g[a][int(rng.integers(len(g[a])))];r,k=g[b][int(rng.integers(len(g[b])))];X.append(shape(make_pair(l,r,rng)));Y.append(a*10+b);GA.append(h);GB.append(k)
    np.savez_compressed(BANK,features=np.asarray(X,np.float32),tokens=np.asarray(Y,np.int16),left_sources=np.asarray(GA,dtype='U64'),right_sources=np.asarray(GB,dtype='U64'));os.chmod(BANK,0o600)
    return dict(known_digit_source_glyph_counts={k:len(v) for k,v in g.items()},generated_pair_variants=len(X),token_classes=len(set(Y)),bank_sha256=hashlib.sha256(BANK.read_bytes()).hexdigest())

class Reader:
    def __init__(self,path=BANK):
        z=np.load(path,allow_pickle=False);self.x=z['features'];self.y=z['tokens'];self.L=z['left_sources'];self.R=z['right_sources']
    def read(self,im,exclude=None,threshold=.92,margin=.010):
        sim=self.x@shape(im);keep=np.ones(len(sim),bool) if exclude is None else (self.L!=exclude)&(self.R!=exclude);ss=[]
        for v in np.unique(self.y):
            a=sim[keep&(self.y==v)]
            if len(a):n=min(3,len(a));ss.append((float(np.partition(a,-n)[-n:].mean()),int(v)))
        if not ss:return None,0.,0.
        ss.sort(reverse=True);s,v=ss[0];d=s-(ss[1][0] if len(ss)>1 else 0);return (f'{v//10}-{v%10}' if s>=threshold and d>=margin else None),s,d

def evaluate(info):
    r=Reader();out=collections.defaultdict(collections.Counter)
    for k,rows in datasets().items():
        for im,z in rows:
            if z['status']!='agreed_readable':continue
            q=original_box(z['rater1_tight_roi_xyxy']);gt=z['reference_value'];ex=z['source_sha256']
            for typ,j in [('plain',False),('jpeg73',True)]:
                c=down(im,j).crop(q)
                for thes,m in [(.90,.006),(.92,.01),(.94,.015),(.96,.02)]:
                    v,p,d=r.read(c,ex,thes,m);s='correct' if v==gt else 'abstain' if v is None else 'wrong';out[k,typ,f'{thes}/{m}','localized'][s]+=1
                    # Deliberately remove left digit portion, retaining only
                    # an incomplete stage-looking source fragment.
                    clip=c.crop((max(1,round(c.width*.35)),0,c.width,c.height));v,p,d=r.read(clip,ex,thes,m);out[k,typ,f'{thes}/{m}','partial_negative']['withheld' if v is None else 'false']+=1
                    if dash_evidence(c):out[k,typ,f'{thes}/{m}','physical_dash_subset'][s]+=1
    return dict(scope='Private prior-development-derived complete token templates, excluding any left/right glyph source equal to query old source hash. Not independent creator/match or prospective validation; localized manually reviewed source crop and generated correlated partial-token negatives. No stage digits absent from bank predicted as fact. No public bank.',bank=info,leave_old_image_out={'/'.join(k):dict(v) for k,v in out.items()})
if __name__=='__main__':print(json.dumps(evaluate(build()),indent=2))
