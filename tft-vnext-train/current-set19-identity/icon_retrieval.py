"""Post-game official-reference retrieval. Not a board-unit classifier.
All image inputs and generated arrays remain local. No image pixels are emitted."""
from __future__ import annotations
import argparse, collections, hashlib, io, json, math, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
EPS=1e-8
SIZE=16
RESAMPLE=Image.Resampling.LANCZOS
def load_rgb(path):
    with Image.open(path) as im:
        if 'A' in im.getbands():
            im=im.convert('RGBA'); bg=Image.new('RGBA',im.size,(20,20,20,255)); bg.alpha_composite(im)
            return bg.convert('RGB')
        return im.convert('RGB')
def crop_fraction(im,frac=1.0,dx=0.0,dy=0.0):
    w,h=im.size; rw=max(1,round(w*frac)); rh=max(1,round(h*frac))
    x=min(max(0,round((w-rw)*.5+dx*w)),w-rw); y=min(max(0,round((h-rh)*.5+dy*h)),h-rh)
    return im.crop((x,y,x+rw,y+rh))
def norm(v):
    v=np.asarray(v,dtype=np.float32).reshape(-1); return v/max(float(np.linalg.norm(v)),EPS)
def features(im):
    a=np.asarray(im.resize((SIZE,SIZE),RESAMPLE),dtype=np.float32)/255
    # Preserve color/hue while normalizing common brightness and contrast changes.
    spatial=norm(a-a.mean(axis=(0,1),keepdims=True))
    lum=a.mean(axis=2); edge=np.r_[np.diff(lum,axis=0).ravel(),np.diff(lum,axis=1).ravel()]
    chrom=norm(a/(a.sum(axis=2,keepdims=True)+0.08))
    color=norm(a.reshape(-1))
    return norm(np.r_[.73*spatial,.24*norm(edge),.36*chrom,.25*color])
class ReferenceMatcher:
    def __init__(self,catalog,private):
        self.rows=[r for r in catalog['rows'] if all('sha256' in r[k] for k in ('icon','splash'))]
        self.ids=[r['canonical_id'] for r in self.rows]; self.bank=[]; self.originals={}
        for r in self.rows:
            for kind in ('icon','splash'):
                p=private/r[kind]['file']; assert hashlib.sha256(p.read_bytes()).hexdigest()==r[kind]['sha256']
                im=load_rgb(p); self.originals[(r['canonical_id'],kind)]=im
                for frac in (1.0,.85,.70):
                    self.bank.append(features(crop_fraction(im,frac)))
        self.bank=np.asarray(self.bank,dtype=np.float32).reshape(len(self.ids),6,-1)
        self.matrix=self.bank.reshape(-1,self.bank.shape[-1])
    def rank(self,im):
        sims=(self.matrix@features(im)).reshape(len(self.ids),6).max(axis=1)
        ix=np.argsort(-sims,kind='stable')
        return [(self.ids[int(i)],float(sims[i])) for i in ix[:3]]
    def predict(self,im,threshold):
        r=self.rank(im); best=r[0]; margin=best[1]-r[1][1]
        return {'canonical_id':best[0] if best[1]>=threshold['score'] and margin>=threshold['margin'] else None,
                'ranked':r,'similarity':best[1],'margin':margin}
def transformed(im,rng,stress=False):
    n=int(rng.choice([12,16,20,24,28,32,40,48,64,80] if stress else [20,24,32,40,48,64]))
    frac=float(rng.uniform(.68,1.0) if stress else rng.uniform(.82,1.0))
    x=float(rng.uniform(-.12,.12) if stress else rng.uniform(-.045,.045))
    y=float(rng.uniform(-.12,.12) if stress else rng.uniform(-.045,.045))
    im=crop_fraction(im,frac,x,y); w,h=im.size
    im=im.resize((n, max(8,round(n*h/w))) if w>h else (max(8,round(n*w/h)),n),RESAMPLE)
    im=ImageEnhance.Brightness(im).enhance(float(rng.uniform(.48,1.45) if stress else rng.uniform(.75,1.25)))
    im=ImageEnhance.Contrast(im).enhance(float(rng.uniform(.55,1.5) if stress else rng.uniform(.85,1.17)))
    if stress and rng.random()<.45: im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.2,.8))))
    if stress and rng.random()<.35:
        a=np.array(im); h,w=a.shape[:2]; side=max(1,min(w,h)//6); yy=int(rng.integers(0,max(1,h-side))); xx=int(rng.integers(0,max(1,w-side)))
        a[yy:yy+side,xx:xx+side]=rng.integers(20,180,size=3);im=Image.fromarray(a)
    if rng.random()<.65:
        b=io.BytesIO(); im.save(b,'JPEG',quality=int(rng.integers(28,90) if stress else rng.integers(55,95))); im=Image.open(io.BytesIO(b.getvalue())).convert('RGB')
    return im

def negative(rng,matcher,kind):
    # Entirely procedural OOV textures or two unrelated source-art fragments; such
    # counterexamples are NOT genuine unknown TFT champions.
    if kind=='noise':
        a=rng.integers(0,256,size=(12,12,3),dtype=np.uint8); return Image.fromarray(a).resize((36,36),RESAMPLE)
    if kind=='geometry':
        yy,xx=np.mgrid[:36,:36]; a=np.zeros((36,36,3),dtype=np.uint8)
        for c in range(3): a[:,:,c]=np.clip(110+90*np.sin(xx*rng.uniform(.05,.5)+yy*rng.uniform(.05,.5)+rng.uniform(0,5)),0,255).astype('uint8')
        return Image.fromarray(a)
    a,b=rng.choice(len(matcher.ids),2,replace=False)
    im1=matcher.originals[(matcher.ids[a],'icon')].resize((32,32),RESAMPLE)
    im2=matcher.originals[(matcher.ids[b],'icon')].resize((32,32),RESAMPLE)
    aa=np.array(im1);bb=np.array(im2); aa[:,16:]=bb[:,16:]
    return Image.fromarray(aa)
def measure(matcher,seed,reps,stress):
    rng=np.random.default_rng(seed); results=[]
    def add(im,label,kind):
        t=time.perf_counter_ns(); ranked=matcher.rank(im); ms=(time.perf_counter_ns()-t)/1e6
        results.append((label,kind,ranked,ms))
    for (ident,kind),im in matcher.originals.items():
        for _ in range(reps): add(transformed(im,rng,stress),ident,kind)
    for _ in range(200):
        for kind in ('noise','geometry','art_mix'): add(negative(rng,matcher,kind),None,kind)
    return results
def summarize(results,th):
    true=wrong=miss=unknown=unknown_false=top1=top3=0; per=collections.defaultdict(collections.Counter); latency=[]
    for label,kind,r,ms in results:
        latency.append(ms); accept=r[0][1]>=th['score'] and r[0][1]-r[1][1]>=th['margin']; first=r[0][0]
        if label is None:
            unknown+=1; unknown_false+=accept; per[kind]['unknown']+=1;per[kind]['false_admit']+=accept
        else:
            top1+=first==label;top3+=label in [i for i,_ in r]
            per[kind]['known']+=1; per[kind]['top1']+=first==label;per[kind]['top3']+=label in [i for i,_ in r]
            true+=accept and first==label;wrong+=accept and first!=label;miss+=not accept
            per[kind]['correct']+=accept and first==label;per[kind]['wrong']+=accept and first!=label;per[kind]['withheld']+=not accept
    known=true+wrong+miss; pred=true+wrong+unknown_false
    return {'known':known,'unknown':unknown,'top1':top1,'top3':top3,'correct_admitted':true,'wrong_admitted':wrong,'withheld_known':miss,'unknown_false_admitted':unknown_false,'precision_all_admits':true/pred if pred else None,'known_exact_recall':true/known,'known_coverage':(true+wrong)/known,'p50_ms':float(np.percentile(latency,50)),'p95_ms':float(np.percentile(latency,95)),'per_kind':dict(per)}
def calibrate(results):
    # Tune global thresholds on fixed-seed calibration only, preferring zero
    # wrong-known and <=1% unknown false admissions, then correct coverage.
    scored=[]
    for score in np.arange(.44,.94,.025):
        for margin in np.arange(.005,.135,.01):
            th={'score':round(float(score),4),'margin':round(float(margin),4)}
            m=summarize(results,th)
            if m['wrong_admitted']==0 and m['unknown_false_admitted']<=.01*m['unknown']:
                scored.append((m['correct_admitted'],-m['unknown_false_admitted'],th['score'],th['margin'],th,m))
    if not scored: 
        t={'score':1.1,'margin':1.1};return t,summarize(results,t)
    best=max(scored,key=lambda x:x[:4]);return best[-2:]
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=Path(__file__).parent);args=p.parse_args()
    root=args.base;cat=json.loads((root/'catalog.json').read_text());m=ReferenceMatcher(cat,root/'private')
    dev=measure(m,192024,4,False); th,cal=calibrate(dev)
    held=measure(m,192025,5,False); hard=measure(m,192026,5,True)
    result={'method':'train-free cosine nearest official reference across 3 crop scales and both icon/splash','reference_ids':len(m.ids),'reference_templates':len(m.ids)*6,'threshold':th,
     'calibration_seed':192024,'ordinary_heldout_seed':192025,'stress_heldout_seed':192026,'calibration':cal,'ordinary_heldout':summarize(held,th),'stress_heldout':summarize(hard,th),
     'independent_current_gameplay_accuracy':None,'independent_current_gameplay_observations':0,'scope':'Synthetic query transforms of same official art, not real match imagery. Procedural negatives and art mixes not representative of unknown champions. No model-training or board-identity claim. Hidden/ambiguous identity withheld. Pre-cropped visual input assumed.'}
    (root/'PUBLIC-REFERENCE-AGGREGATE.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    # Save only reference source configuration/threshold; rebuild feature bank at local runtime from authorized assets.
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()
