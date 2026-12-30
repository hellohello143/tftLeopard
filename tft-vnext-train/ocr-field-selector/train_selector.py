"""Two-stage field-specific candidate selector, synthetic-only learned gate.
No real/private model weights, diagnostic images or labels enter selector fit/map/threshold.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='2'
import argparse,json,pathlib,hashlib,sys,time
from functools import lru_cache
import numpy as np
from scipy.special import softmax,expit
from scipy.stats import beta
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.isotonic import IsotonicRegression
HERE=pathlib.Path(__file__).resolve().parent;ROBUST=HERE.parent/'ocr-resolution-robust'
sys.path.insert(0,str(ROBUST))
import train_resolution as rr
o=rr.o
FIELDS=('stage','level','gold')
OSI=[str(pathlib.Path('/usr/share/fonts/truetype/osifont')/n) for n in ('osifont.ttf','osifont-italic.ttf')]
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def dump(p,d):pathlib.Path(p).write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
@lru_cache(maxsize=3)
def weights(field):
    oldpath,old,t0,th0=rr.prior(field);newpath=ROBUST/f'{field}-weights.npz'
    with np.load(newpath,allow_pickle=False) as f:new=[f[f'p{i}'] for i in range(6)];t1=float(f['temp']);th1=float(f['threshold']);sth1=float(f['strict_threshold']);mx=f['map_x'];my=f['map_y']
    return oldpath,newpath,old,t0,th0,new,t1,th1,sth1,mx,my
def one(p,temp,x,field,mapper=None):
    z=o.forward(x,p)[0];q=softmax(z/temp,axis=-1)
    raw,s=o.decode(z,'stage' if field=='stage' else 'numeric',temp)
    if field=='level':
        raw=[v if v is not None and 1<=int(v)<=10 else None for v in raw];s=np.where([v is not None for v in raw],s,0.)
    c=s if mapper is None else np.interp(s,mapper[0],mapper[1])
    c=np.where([v is not None for v in raw],c,0.)
    sort=np.sort(q,axis=-1);maxp=sort[:,:,-1];margin=maxp-sort[:,:,-2]
    entropy=-np.sum(q*np.log(np.maximum(q,1e-10)),axis=-1)
    length=np.array([len(v) if v is not None else 0 for v in raw],dtype=float).reshape(-1,1)/3
    return raw,s,c,np.concatenate((maxp,margin,entropy,q[:,3,1:2],length),axis=1)
def features(x,field):
    _,_,p0,t0,th0,p1,t1,th1,sth1,mx,my=weights(field)
    a0,s0,c0,f0=one(p0,t0,x,field);a1,s1,c1,f1=one(p1,t1,x,field,(mx,my))
    agree=np.array([a==b and a is not None for a,b in zip(a0,a1)],np.float32).reshape(-1,1)
    valid0=np.array([v is not None for v in a0],np.float32).reshape(-1,1);valid1=np.array([v is not None for v in a1],np.float32).reshape(-1,1)
    # Symmetric candidate representation, model-specific flags + contrast/geometry; all inputs derived from candidate pixels.
    def encode(score,conf,desc,other_score,other_conf,other_desc,valid,other_valid,model_id):
        s=np.asarray(score).reshape(-1,1);c=np.asarray(conf).reshape(-1,1);os=np.asarray(other_score).reshape(-1,1);oc=np.asarray(other_conf).reshape(-1,1)
        return np.concatenate([x[:,-6:],np.full((len(x),1),model_id),agree,valid,other_valid,s,c,os,oc,np.log(np.maximum(s,1e-6)),np.log(np.maximum(os,1e-6)),c-oc,agree*c,agree*oc,desc,other_desc],axis=1)
    return a0,a1,s0,c1,encode(s0,c0,f0,s1,c1,f1,valid0,valid1,0),encode(s1,c1,f1,s0,c0,f0,valid1,valid0,1)
def gen(n,seed,fonts,field,stress=.65):
    a=int(n*stress);x1,y1,m1=rr.dataset(a,seed,fonts,field,'stress');x2,y2,m2=rr.dataset(n-a,seed+11003,fonts,field,'train')
    return np.concatenate([x1,x2]),np.concatenate([y1,y2]),np.concatenate([m1,m2])
def design(x,y,field):
    a,b,s,c,f0,f1=features(x,field);t=rr.truth(y,field)
    m0=np.array([v is not None for v in a]);m1=np.array([v is not None for v in b])
    z=np.concatenate([f0[m0],f1[m1]])
    y0=np.array([p==q and q is not None for p,q in zip(a,t)],np.int8);y1=np.array([p==q and q is not None for p,q in zip(b,t)],np.int8)
    return z,np.concatenate([y0[m0],y1[m1]])
def rank(x,field,mean,scale,coef,inter):
    a,b,s,c,f0,f1=features(x,field)
    p0=expit(((f0-mean)/scale)@coef+inter);p1=expit(((f1-mean)/scale)@coef+inter)
    p0=np.where([v is not None for v in a],p0,0.);p1=np.where([v is not None for v in b],p1,0.)
    pick=(p1>p0).astype(np.int8)
    selected=[b[i] if pick[i] else a[i] for i in range(len(a))]
    score=np.maximum(p0,p1)
    return selected,score,pick,a,b,s,c,p0,p1
def calibrate_threshold(a,s,t,err,negative_limit):
    valid=np.array([v is not None for v in a]);ok=np.array([v==truth and truth is not None for v,truth in zip(a,t)]);neg=np.array([v is None for v in t]);nneg=int(neg.sum())
    result=None
    if nneg<100:return {'threshold':1.01,'reason':'insufficient synthetic negatives'}
    for threshold in np.linspace(.0,.999,201):
        accept=valid&(s>=threshold);n=int(accept.sum())
        if n<100:continue
        e=int((accept&~ok).sum());fp=int((accept&neg).sum())
        upper=1. if e==n else float(beta.ppf(.95,e+1,n-e))
        negupper=1. if fp==nneg else float(beta.ppf(.95,fp+1,nneg-fp))
        if upper<=err and negupper<=negative_limit:
            result={'threshold':float(threshold),'accepted':n,'errors':e,'negative_count':nneg,'negative_false_accept':fp,'nominal_unadjusted_selective_upper':upper,'nominal_unadjusted_negative_upper':negupper};break
    return result or {'threshold':1.01,'reason':'no synthetic threshold satisfied both risk limits'}
def evaluate(x,y,m,field,mean,scale,coef,inter,iso,default,strict):
    selected,s,pick,a,b,s0,s1,p0,p1=rank(x,field,mean,scale,coef,inter);tt=rr.truth(y,field)
    confidence=np.where(np.array([v is not None for v in selected]),iso.predict(s),0.)
    _,_,_,_,th0,_,_,th1,sth1,_,_=weights(field)
    prior_pred=a;new_pred=b
    agree=[v if v is not None and v==w and q>=th0 and r>=th1 else None for v,w,q,r in zip(a,b,s0,s1)]
    result={'prior_fixed':o.metrics(prior_pred,s0,tt,th0),'resolution_fixed':o.metrics(new_pred,s1,tt,th1),'resolution_strict':o.metrics(new_pred,s1,tt,sth1),'fixed_agreement':o.metrics(agree,np.array([1. if v is not None else 0. for v in agree]),tt,.5),
        'selector_raw_candidate':o.metrics(selected,confidence,tt,0.),'selector_default':o.metrics(selected,confidence,tt,default['threshold']),'selector_strict':o.metrics(selected,confidence,tt,strict['threshold']),
        'raw_winner_calibration':rr.calib_stats(selected,s,tt),'mapped_winner_calibration':rr.calib_stats(selected,confidence,tt),'winner_model_counts':{'prior':int((pick==0).sum()),'resolution':int((pick==1).sum())}}
    return result
def run(field,n=12000):
    begin=time.monotonic();offset=1000*FIELDS.index(field)
    seeds={k:v+offset for k,v in {'gate_fit':111071,'gate_map':222079,'gate_threshold':333091,'new_osi_test':444097,'latin_retest':555109,'noto_fresh_test':666131}.items()}
    counts={'gate_fit':n,'gate_map':4000,'gate_threshold':5000,'new_osi_test':4500,'latin_retest':4500,'noto_fresh_test':2500}
    train=gen(n,seeds['gate_fit'],o.TRAIN_FONTS,field);x,y,_=train;Z,Y=design(x,y,field)
    print(field,'gate fit',len(x),'synthetic',len(Y),'candidate instances',flush=True);scaler=StandardScaler().fit(Z);clf=LogisticRegression(C=.35,max_iter=200,random_state=seeds['gate_fit']).fit(scaler.transform(Z),Y)
    mean,scale,coef,inter=scaler.mean_,scaler.scale_,clf.coef_[0],float(clf.intercept_[0])
    xm,ym,_=gen(counts['gate_map'],seeds['gate_map'],o.TRAIN_FONTS,field)
    a,s,*_=rank(xm,field,mean,scale,coef,inter);t=rr.truth(ym,field);keep=np.array([v is not None for v in a]);iso=IsotonicRegression(out_of_bounds='clip').fit(s[keep],np.array([v==q and q is not None for v,q in zip(a,t)],float)[keep])
    xt,yt,_=gen(counts['gate_threshold'],seeds['gate_threshold'],o.TRAIN_FONTS,field)
    a,s,*_=rank(xt,field,mean,scale,coef,inter);t=rr.truth(yt,field);conf=np.where([v is not None for v in a],iso.predict(s),0.)
    default=calibrate_threshold(a,conf,t,.04,.02);strict=calibrate_threshold(a,conf,t,.01,.01)
    np.savez_compressed(HERE/f'{field}-selector.npz',mean=mean,scale=scale,coef=coef,intercept=np.array(inter),map_x=iso.X_thresholds_,map_y=iso.y_thresholds_,threshold=np.array(default['threshold']),strict_threshold=np.array(strict['threshold']))
    tests={}
    for name,fonts in [('new_osi_test',OSI),('latin_retest',rr.LM),('noto_fresh_test',o.TEST_FONTS)]:
        data=gen(counts[name],seeds[name],fonts,field,stress=.78);tests[name]=evaluate(*data,field,mean,scale,coef,inter,iso,default,strict)
    oldp,newp,*_=weights(field)
    result={'field':field,'scope':'Synthetic only two-stage selector: frozen prior and robust candidates, trained logistic candidate exact-correctness model, winner isotonic calibration, separate risk/hidden threshold split. No game pixels/labels or private real-derived model weights. OSIFONT test font family not used by prior, robust, or selector fitting.','source_candidate_sha256':[sha(oldp),sha(newp)],'seeds':seeds,'counts':counts,'candidate_fit_rows':len(Y),'default_threshold_selection':default,'strict_threshold_selection':strict,'tests':tests,'elapsed_seconds':time.monotonic()-begin}
    dump(HERE/f'{field}-selector-metrics.json',result)
    r=tests['new_osi_test'];print(field,'OSIFONT',r['prior_fixed'],r['resolution_fixed'],r['selector_default'],flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--samples',type=int,default=12000);x=a.parse_args()
    for field in FIELDS:run(field,x.samples)
