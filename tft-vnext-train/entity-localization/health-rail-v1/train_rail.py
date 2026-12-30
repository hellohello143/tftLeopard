"""Generate procedural boards/rails; fit and freeze a small first-stage classifier."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from sklearn.ensemble import ExtraTreesClassifier
import joblib
from rail import candidate_features
P=Path(__file__).resolve().parent
def scene(seed):
    rng=np.random.default_rng(seed);w,h=512,288
    a=rng.integers(0,255,(12,22,3),dtype=np.uint8)
    ar=np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC),np.float32)*.65+20
    ar+=rng.normal(0,rng.uniform(1,13),ar.shape).astype(np.float32)
    im=Image.fromarray(np.clip(ar,0,255).astype(np.uint8));d=ImageDraw.Draw(im)
    col=lambda:tuple(rng.integers(12,245,3).tolist())
    for _ in range(55):
        x,y=rng.integers([0,0],[w-24,h-20]);ww,hh=rng.integers([4,2],[42,35]);b=(x,y,x+ww,y+hh)
        if rng.random()<.54:d.rectangle(b,outline=col(),fill=col(),width=int(rng.integers(1,4)))
        else:d.ellipse(b,outline=col(),fill=col())
    gt=[]
    for _ in range(16):
        x=int(rng.integers(35,w-50));y=int(rng.integers(18,int(.76*h)));bw=int(rng.integers(14,29));bh=int(rng.integers(3,6))
        if any(abs(y-g[1])<10 and abs(x-g[0])<35 for g in gt):continue
        cx=x+bw/2;bottom=y+bh+rng.integers(18,45)
        d.polygon([(cx-4,y+bh+2),(cx+5,y+bh+1),(cx+10,bottom-5),(cx-9,bottom)],fill=col(),outline=col())
        shell=tuple(rng.integers(0,70,3).tolist());back=tuple(rng.integers(15,70,3).tolist())
        d.rectangle([x,y,x+bw-1,y+bh-1],fill=shell);d.rectangle([x+1,y+1,x+bw-2,y+bh-2],fill=back)
        color=[(149,24,51),(18,158,94),(220,181,49),(39,121,185),(94,28,51),(62,99,83)][rng.integers(0,6)]
        fill=int(rng.integers(1,bw-1));d.rectangle([x+1,y+1,x+fill,y+bh-2],fill=color)
        if rng.random()<.65:d.line((x+2,y,x+bw-3,y),fill=tuple(rng.integers(55,135,3).tolist()))
        if rng.random()<.45:d.polygon([(x-3,y+bh/2),(x,y-1),(x+1,y+bh)],fill=shell,outline=(115,129,143))
        gt.append([x,y,x+bw,y+bh])
    if rng.random()<.40:im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.1,.50))))
    return im,gt
def near(b,g):
    l,t,r,u=b;x,y,z,v=g;wg=z-x
    overlap=max(0,min(r,z)-max(l,x))/max(1,max(r,z)-min(l,x))
    return abs((t+u-y-v)/2)<=2 and overlap>=.50
def collect(seeds):
    x=[];ys=[];covered=0;total=0
    for seed in seeds:
        im,g=scene(seed);f,boxes,_=candidate_features(im);classes=[any(near(b,v) for v in g) for b in boxes]
        x.append(f);ys.extend(classes);covered+=sum(any(near(b,v) for b in boxes) for v in g);total+=len(g)
    return np.concatenate(x),np.array(ys,dtype=int),[covered,total]
def main(out,report):
    x,y,prop=collect(range(25400,25465));a,labels,pc=collect(range(26400,26415));t,tt,pt=collect(range(27400,27415))
    assert y.sum()>=60 and labels.sum()>=20
    model=ExtraTreesClassifier(n_estimators=64,min_samples_leaf=3,max_depth=12,class_weight='balanced',random_state=895,n_jobs=1).fit(x,y)
    sc=model.predict_proba(a)[:,1];val=model.predict_proba(t)[:,1]
    ths=np.arange(.05,.951,.05)
    def counts(s,ys,th):
        yes=s>=th;tp=int((yes&(ys==1)).sum());fp=int((yes&(ys==0)).sum());fn=int((~yes&(ys==1)).sum())
        return {'tp':tp,'fp':fp,'fn':fn,'f1':2*tp/max(1,2*tp+fp+fn)}
    th=max(ths,key=lambda q:(counts(sc,labels,q)['f1'],q))
    joblib.dump({'model':model,'threshold':float(th)},out,compress=3)
    report.write_text(json.dumps({'scope':'Original generated scenes and colored/dark rails; no external pixel data, no screenshot fitting. Candidate recall is against procedural rails only, not unit bodies. Classification scores are not probabilities of known game state. Threshold chosen only on synthetic calibration candidate F1.',
       'scenes':[65,15,15],'fit_candidates':len(y),'fit_positive':int(y.sum()),'candidate_recalled_per_total':{'fit':prop,'cal':pc,'test':pt},'threshold':float(th),
       'cal':counts(sc,labels,th),'test':counts(val,tt,th),'model_sha256':hashlib.sha256(out.read_bytes()).hexdigest()},indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--report',type=Path,required=True);v=p.parse_args();main(v.out,v.report)
