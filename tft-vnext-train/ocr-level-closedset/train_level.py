"""Synthetic-only level-specific closed-set 0(invalid/hidden) + 1..10 classifier."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='2'
import pathlib,sys,json,hashlib,time,argparse
import numpy as np
from scipy.special import softmax
from scipy.optimize import minimize_scalar
from scipy.stats import beta
from sklearn.isotonic import IsotonicRegression
HERE=pathlib.Path(__file__).resolve().parent;ROBUST=HERE.parent/'ocr-resolution-robust'
sys.path.insert(0,str(ROBUST));import train_resolution as rr
o=rr.o
OSI=[str(pathlib.Path('/usr/share/fonts/truetype/osifont')/n) for n in ('osifont.ttf','osifont-italic.ttf')]
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def dump(p,v):pathlib.Path(p).write_text(json.dumps(v,indent=2,sort_keys=True,default=lambda x:x.item() if isinstance(x,np.generic) else str(x))+'\n')
def target(y):
    result=np.zeros(len(y),np.int64);valid=y[:,3]==1
    result[valid]=y[valid,0]
    result[valid&(y[:,1]!=o.BLANK)]=10
    return result
def augment_features(x):
    # Gradient orientation and shape projection complement raw two-view features.
    H,W=o.HEIGHT,o.WIDTH;im=x[:,:H*W].reshape(-1,H,W)
    dx=np.diff(im,axis=2,prepend=im[:,:,:1]);dy=np.diff(im,axis=1,prepend=im[:,:1,:]);mag=np.sqrt(dx*dx+dy*dy)
    ang=(np.arctan2(dy,dx)%np.pi)*8/np.pi;ori=np.minimum(7,ang.astype(np.int32))
    cells=[]
    for yy in (0,7):
      for xx in range(0,42,7):
        m=mag[:,yy:yy+7,xx:xx+7];a=ori[:,yy:yy+7,xx:xx+7]
        hist=np.stack([(m*(a==b)).sum((1,2)) for b in range(8)],axis=1);hist/=np.sqrt((hist*hist).sum(1,keepdims=True)+.01);cells.append(hist)
    profile=np.concatenate([im.mean(1),im.mean(2),mag.mean(1),mag.mean(2)],axis=1)
    return np.concatenate([x,*cells,profile],axis=1).astype(np.float32)
def forward(x,p):
    a=np.maximum(0,x@p[0]+p[1]);b=np.maximum(0,a@p[2]+p[3]);return b@p[4]+p[5],(x,a,b)
def init(seed,dim):
    rng=np.random.default_rng(seed)
    with np.load(ROBUST/'level-weights.npz',allow_pickle=False) as f:
        # Synthetic-only prior first two layers, new closed-set output head; extra HOG features start small.
        w=np.concatenate([f['p0'],rng.normal(0,.005,size=(dim-o.ND,f['p0'].shape[1])).astype(np.float32)],axis=0)
        return [w,f['p1'].copy(),f['p2'].copy(),f['p3'].copy(),rng.normal(0,.12,size=(f['p3'].size,11)).astype(np.float32),np.zeros(11,np.float32)]
def fit(initial,x,y,xv,yv,seed,epochs=22,lr=.00075,anchor_l2=.00015):
    rng=np.random.default_rng(seed);p=[v.copy() for v in initial];p0=[v.copy() for v in initial];m=[np.zeros_like(v) for v in p];v=[np.zeros_like(w) for w in p];best=None;bestloss=float('inf');steps=0;log=[]
    for epoch in range(epochs):
      order=rng.permutation(len(x));loss=0;rate=lr*(1 if epoch<epochs*.7 else .4)
      for i in range(0,len(x),256):
        ids=order[i:i+256];z,cache=forward(x[ids],p);h0,h,h2=cache;q=softmax(z,axis=1);tar=y[ids]
        loss-=float(np.log(np.maximum(q[np.arange(len(ids)),tar],1e-12)).sum());q[np.arange(len(ids)),tar]-=1
        dz=q/len(ids);d2=(dz@p[4].T)*(h2>0);d1=(d2@p[2].T)*(h>0)
        grads=[h0.T@d1,d1.sum(0),h.T@d2,d2.sum(0),h2.T@dz,dz.sum(0)]
        steps+=1
        for j,g in enumerate(grads):
          g+=anchor_l2*(p[j]-p0[j]);m[j]=.9*m[j]+.1*g;v[j]=.999*v[j]+.001*g*g;p[j]-=rate*(m[j]/(1-.9**steps))/(np.sqrt(v[j]/(1-.999**steps))+1e-7)
      z,_=forward(xv,p);q=softmax(z,axis=1);vl=float(-np.log(np.maximum(q[np.arange(len(yv)),yv],1e-12)).mean())
      if vl<bestloss:bestloss=vl;best=[w.copy() for w in p]
      log.append({'epoch':epoch+1,'train_nll':loss/len(x),'monitor_nll':vl});print(log[-1],flush=True)
    return best,log
def raw(p,x,temp=1.):
    q=softmax(forward(x,p)[0]/temp,axis=1);cls=q.argmax(1);s=q[np.arange(len(q)),cls];cand=[str(v) if v!=0 else None for v in cls]
    return cand,np.where(cls!=0,s,0.)
def truths(y):return [str(v) if v else None for v in y]
def choose(a,s,t,maxerr,maxneg):
    good=np.array([p==q and q is not None for p,q in zip(a,t)]);neg=np.array([q is None for q in t]);valid=np.array([p is not None for p in a]);nn=int(neg.sum())
    if nn<100:return {'threshold':1.01,'reason':'too few invalid negatives'}
    for th in np.linspace(0.,.999,201):
        accepts=valid&(s>=th);n=int(accepts.sum());err=int((accepts&~good).sum());fp=int((accepts&neg).sum())
        if n<100:continue
        up=1. if n==err else float(beta.ppf(.95,err+1,n-err));un=1. if fp==nn else float(beta.ppf(.95,fp+1,nn-fp))
        if up<=maxerr and un<=maxneg:return {'threshold':float(th),'accepts':n,'wrong':err,'negative_count':nn,'negative_asserts':fp,'nominal_unadjusted_error_upper':up,'nominal_unadjusted_negative_upper':un}
    return {'threshold':1.01,'reason':'insufficient synthetic calibration coverage/risk'}
def calibration(p,xm,ym,xt,yt):
    from scipy.optimize import minimize_scalar
    z,_=forward(xm,p)
    def nll(t):
        q=softmax(z/t,axis=1);return float(-np.log(np.maximum(q[np.arange(len(ym)),ym],1e-12)).mean())
    temp=float(minimize_scalar(nll,bounds=(.35,5.),method='bounded').x)
    a,s=raw(p,xm,temp);t=truths(ym);keep=np.array([v is not None for v in a])
    iso=IsotonicRegression(out_of_bounds='clip').fit(s[keep],np.array([v==w and w is not None for v,w in zip(a,t)],float)[keep])
    b,r=raw(p,xt,temp);c=np.where([v is not None for v in b],iso.predict(r),0.);tt=truths(yt)
    default=choose(b,c,tt,.04,.02);strict=choose(b,c,tt,.01,.01)
    return temp,iso,default,strict
def gen(n,s,fonts,mode):
    x,y,meta=rr.dataset(n,s,fonts,'level',mode);return x,target(y),meta
def main(n=45000,epochs=22):
    start=time.monotonic();seeds={'train':188901,'monitor':288907,'map':399019,'threshold':499021,'osi_fresh':599033,'latin_fresh':699037,'noto_fresh':799049,'weights':899087}
    counts={'train':n,'monitor':2500,'map':4000,'threshold':5000,'osi_fresh':6000,'latin_fresh':6000,'noto_fresh':4000}
    d={}
    for k in ('train','monitor','map','threshold'):
        x,y,m=gen(counts[k],seeds[k],o.TRAIN_FONTS,'train' if k=='train' else 'stress')
        d[k]=(augment_features(x),y,m);print(k,'ready',round(time.monotonic()-start,2),flush=True)
    initial=init(seeds['weights'],d['train'][0].shape[1]);p,log=fit(initial,*d['train'][:2],*d['monitor'][:2],seeds['weights'],epochs)
    temp,iso,default,strict=calibration(p,*d['map'][:2],*d['threshold'][:2])
    np.savez_compressed(HERE/'level-closedset-synthetic.npz',**{f'p{i}':w for i,w in enumerate(p)},temp=np.array(temp),threshold=np.array(default['threshold']),strict_threshold=np.array(strict['threshold']),map_x=iso.X_thresholds_,map_y=iso.y_thresholds_)
    p0,t0,th0=rr.prior('level')[1:]
    with np.load(ROBUST/'level-weights.npz',allow_pickle=False) as f:p1=[f[f'p{i}'] for i in range(6)];t1=float(f['temp']);th1=float(f['threshold']);sth1=float(f['strict_threshold']);mx=f['map_x'];my=f['map_y']
    res={}
    for name,fonts in [('osi_fresh',OSI),('latin_fresh',rr.LM),('noto_fresh',o.TEST_FONTS)]:
        base,y,meta=gen(counts[name],seeds[name],fonts,'stress');tt=truths(y);a,s=raw(p,augment_features(base),temp);cs=np.where([v is not None for v in a],iso.predict(s),0.)
        b,sb=rr.decoded(p0,base,'level',t0);c,sc=rr.decoded(p1,base,'level',t1);mc=np.where([v is not None for v in c],np.interp(sc,mx,my),0.)
        res[name]={'prior':o.metrics(b,sb,tt,th0),'resolution_default':o.metrics(c,mc,tt,th1),'resolution_strict':o.metrics(c,mc,tt,sth1),'closed_raw_candidate':o.metrics(a,cs,tt,0.),'closed_default':o.metrics(a,cs,tt,default['threshold']),'closed_strict':o.metrics(a,cs,tt,strict['threshold']),'raw_calibration':rr.calib_stats(a,s,tt),'mapped_calibration':rr.calib_stats(a,cs,tt),'class_exact_visible':{}}
        for cls in range(1,11):
            idx=np.flatnonzero(y==cls)
            res[name]['class_exact_visible'][str(cls)]={'count':int(len(idx)),'closed_default_correct':sum(a[i]==tt[i] and cs[i]>=default['threshold'] for i in idx),'prior_correct':sum(b[i]==tt[i] and sb[i]>=th0 for i in idx)}
    report={'scope':'synthetic-only level closed set; hidden/invalid class 0; HOG+projection+raw views; initialized from synthetic-only feature layers; no private checkpoints or actual game labels used. All holdout font families excluded from fitting.','seeds':seeds,'counts':counts,'epochs':epochs,'fit_log':log,'default':default,'strict':strict,'temperature':temp,'tests':res,'elapsed_seconds':time.monotonic()-start}
    dump(HERE/'level-closedset-synthetic-metrics.json',report)
    print('level final',res['osi_fresh']['closed_default'],flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--samples',type=int,default=45000);a.add_argument('--epochs',type=int,default=22);x=a.parse_args();main(x.samples,x.epochs)
