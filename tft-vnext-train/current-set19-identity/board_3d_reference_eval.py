"""Offline 3D model reference retrieval pilot, not a trained board classifier.
Same asset source across gallery and held-out poses. No genuine match proof.
Generated query crops and reference features are transient; only aggregate results saved."""
from pathlib import Path
import collections,json,hashlib,math,time
import numpy as np
from PIL import Image,ImageFilter,ImageEnhance
ROOT=Path(__file__).resolve().parent
RENDERS=ROOT/'private/3d-renders'
EPS=1e-9
SIZE=40
def n(x): 
    x=np.asarray(x,dtype='float32').ravel();return x/max(float(np.linalg.norm(x)),EPS)
def unit_crop(im):
    a=np.asarray(im.convert('RGBA'))[...,3]; ys,xs=np.where(a>20)
    if len(xs)<120: return None
    x1,x2,y1,y2=min(xs),max(xs)+1,min(ys),max(ys)+1
    if min(x2-x1,y2-y1)<8:return None
    return im.crop((x1,y1,x2,y2))
def make_input(im,rng,stress=False,oracle=False):
    obj=unit_crop(im)
    if obj is None:return None,None
    if oracle:
        rgba=obj.resize((SIZE,SIZE),Image.Resampling.LANCZOS);a=np.array(rgba);return a[:,:,:3],a[:,:,3]/255
    pal=[(91,139,120),(114,109,86),(88,104,133),(150,119,153),(125,132,110),(68,68,87),(181,155,113)]
    side=int(rng.integers(22,45) if stress else rng.integers(34,65))
    frac=float(rng.uniform(.58,.94) if stress else rng.uniform(.76,.98))
    w,h=obj.size; ratio=side*frac/max(w,h); shape=(max(4,round(w*ratio)),max(4,round(h*ratio)))
    obj=obj.resize(shape,Image.Resampling.LANCZOS); obj=ImageEnhance.Brightness(obj).enhance(float(rng.uniform(.7,1.3)))
    bg=np.zeros((side,side,4),dtype=np.uint8);bg[:,:,:3]=pal[int(rng.integers(len(pal)))];bg[:,:,3]=255
    noise=rng.normal(0,7 if stress else 3,size=(side,side,1));bg[:,:,:3]=np.clip(bg[:,:,:3].astype(float)+noise,0,255).astype(np.uint8)
    b=Image.fromarray(bg);x=max(0,(side-shape[0])//2+int(rng.integers(-1,2)));y=max(0,(side-shape[1])//2+int(rng.integers(-1,2)));b.alpha_composite(obj,(x,y))
    if stress and rng.random()<.5: b=b.filter(ImageFilter.GaussianBlur(.55))
    a=np.asarray(b.convert('RGB').resize((SIZE,SIZE),Image.Resampling.BILINEAR))
    return a,None
def feature(rgb,mask):
    if mask is None:
        # No oracle segmentation: crude central/background-contrast attention.
        arr=rgb.astype(float)/255; border=np.r_[arr[:3].reshape(-1,3),arr[-3:].reshape(-1,3),arr[:,:3].reshape(-1,3),arr[:,-3:].reshape(-1,3)]
        back=np.median(border,axis=0);diff=np.linalg.norm(arr-back,axis=2)
        y,x=np.mgrid[:SIZE,:SIZE];sp=np.exp(-((x-SIZE/2)**2+(y-SIZE/2)**2)/(2*(SIZE*.31)**2))
        mask=np.clip((diff-.065)/.22,0,1)*sp
    hsv=np.asarray(Image.fromarray(rgb).convert('HSV'),dtype=float)/255
    hue=(hsv[:,:,0]*12).astype(int).clip(0,11);sat=(hsv[:,:,1]*5).astype(int).clip(0,4);val=(hsv[:,:,2]*5).astype(int).clip(0,4)
    def hist(v,weights,bins):return n(np.bincount(v.ravel(),weights=weights.ravel(),minlength=bins))
    hs=hist(hue*5+sat,mask*(.25+.75*hsv[:,:,1]),60)
    v=hist(val,mask,5);s=hist(sat,mask,5)
    colors=n(np.array([np.sum(rgb[:,:,c]/255*mask)/(mask.sum()+EPS) for c in range(3)]))
    # Region occupancy/palette provides shape context, but less weight than palette due view variability.
    shape=[]; local=[]
    for yy in (0,10,20,30):
      for xx in (0,10,20,30):
        part=mask[yy:yy+10,xx:xx+10];shape.append(part.mean())
        for c in (0,1,2):local.append((rgb[yy:yy+10,xx:xx+10,c]*part).sum()/(part.sum()+EPS)/255)
    return n(np.r_[.65*hs,.23*v,.16*s,.18*colors,.20*n(shape),.15*n(local)])
def data():
    allrows=[]
    for f in sorted(RENDERS.glob('manifest-*.json')):
        allrows.extend(json.loads(f.read_text()))
    assert len(allrows)==100
    out=[]
    for r in allrows:
        p=RENDERS/r['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
        im=Image.open(p).convert('RGBA')
        phase='gallery' if r['pose_request']=='bind' or (r['pose_request']=='idle' and r['azimuth_deg'] in (45,135)) else 'heldout'
        out.append((r,im,phase))
    return out
def bank(allrows,ids,oracle):
    rng=np.random.default_rng(1980);f=[];labels=[]
    for r,im,phase in allrows:
        if phase!='gallery' or r['canonical_id'] not in ids:continue
        for _ in range(4 if not oracle else 1):
            rgb,mask=make_input(im,rng,False,oracle)
            if rgb is None:continue
            f.append(feature(rgb,mask)); labels.append(r['canonical_id'])
    return np.asarray(f),np.asarray(labels)
def rank(f,labels,feat):
    sim=f@feat; best={}
    for ident,score in zip(labels,sim):best[str(ident)]=max(best.get(str(ident),-2),float(score))
    return sorted(best.items(),key=lambda p:-p[1])[:3]
def samples(allrows,ids,oracle,seed,phase,stress=False,include_held_oov=False):
    f,labels=bank(allrows,ids,oracle); rng=np.random.default_rng(seed); rows=[];low_quality=0
    reps=1 if oracle else 5
    for r,im,p in allrows:
        if phase!=p:continue
        label=r['canonical_id'] if r['canonical_id'] in ids else None
        if label is None and not include_held_oov:continue
        for _ in range(reps):
            rgb,mask=make_input(im,rng,stress,oracle)
            if rgb is None:low_quality+=1;continue
            t=time.perf_counter_ns();rr=rank(f,labels,feature(rgb,mask));ms=(time.perf_counter_ns()-t)/1e6
            rows.append((label,rr,ms))
    # Procedural non-unit negatives are not real unknown units.
    for _ in range(100):
        rgb=np.empty((SIZE,SIZE,3),dtype=np.uint8);rgb[:]=rng.integers(30,210,size=3)
        yy,xx=np.mgrid[:SIZE,:SIZE];blob=((yy-rng.integers(5,35))**2+(xx-rng.integers(5,35))**2)<rng.integers(30,180)
        rgb[blob]=rng.integers(0,255,size=3);mask=blob.astype(float) if oracle else None
        t=time.perf_counter_ns();rr=rank(f,labels,feature(rgb,mask));ms=(time.perf_counter_ns()-t)/1e6;rows.append((None,rr,ms))
    return rows,low_quality,len(f)
def metrics(rows,th):
    s=collections.Counter();ms=[]
    for label,ranked,t in rows:
        ms.append(t);s['known' if label is not None else 'oov']+=1
        top=ranked[0][0]; accept=ranked[0][1]>=th[0] and ranked[0][1]-ranked[1][1]>=th[1]
        if label is None:s['oov_false_admitted']+=accept
        else:
            s['top1']+=top==label;s['top3']+=label in [x[0] for x in ranked]
            s['correct_admitted']+=accept and top==label;s['wrong_known_admitted']+=accept and top!=label;s['known_withheld']+=not accept
    for k in ('known','oov','oov_false_admitted','top1','top3','correct_admitted','wrong_known_admitted','known_withheld'):s[k]+=0
    return dict(s)|{'p95_ms':float(np.percentile(ms,95)),'admission_precision':s['correct_admitted']/max(1,s['correct_admitted']+s['wrong_known_admitted']+s['oov_false_admitted'])}
def calibrate(rows):
    possibilities=[]
    for sc in np.arange(.80,1.002,.01):
        for mg in np.arange(0.005,.201,.01):
            t=(round(float(sc),3),round(float(mg),3));m=metrics(rows,t)
            if not m['wrong_known_admitted'] and m['oov_false_admitted']<=1: possibilities.append((m['correct_admitted'],-m['oov_false_admitted'],t))
    return max(possibilities)[-1] if possibilities else (1.1,1.1)
def main():
    rows=data(); ids=set(r['canonical_id'] for r,im,p in rows)
    out={'scope':'same source model assets, independent camera/pose reference split, generated backgrounds. Not match footage, no real unit accuracy. Oracle alpha only ideal template reference; real queries lack alpha. No learned classifier or official assets distributed.','source_models':10,'canonical_ids':len(ids),'rendered_views':len(rows),'gallery_views':sum(p=='gallery' for r,im,p in rows),'heldout_views':sum(p=='heldout' for r,im,p in rows),'experiments':[]}
    for oracle in (True,False):
        for open_set in (False,True):
            selected=ids-{'DA_19_Ahri','DA_BaronNashor19'} if open_set else ids
            cal,calbad,nf=samples(rows,selected,oracle,20011,'gallery',False,False)
            th=calibrate(cal)
            test,lowquality,nf=samples(rows,selected,oracle,20012,'heldout',False,open_set)
            stress,stressbad,_=samples(rows,selected,oracle,20013,'heldout',True,open_set)
            out['experiments'].append({'oracle_alpha':oracle,'open_set_stress':open_set,'gallery_canonical_ids':len(selected),'heldout_other_exact_model_ids':2 if open_set else 0,'template_vectors':nf,'thresholds':list(th),'calibration_same_view_transform':metrics(cal,th),'heldout_unseen_view':metrics(test,th),'heldout_unseen_view_stress':metrics(stress,th),'low_quality_calibration_queries':calbad,'low_quality_heldout_queries':lowquality,'low_quality_stress_queries':stressbad})
    (ROOT/'PUBLIC-3D-REFERENCE-AGGREGATE.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
