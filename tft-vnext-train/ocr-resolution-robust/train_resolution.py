"""Synthetic-only resolution-robust OCR adaptation. No private real-tuned weights or game assets."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='2'
import collections,hashlib,io,json,pathlib,sys,time,argparse
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.special import softmax
from scipy.optimize import minimize_scalar
from sklearn.isotonic import IsotonicRegression
HERE=pathlib.Path(__file__).resolve().parent;OLD=HERE.parent/'sequence-ocr'
sys.path.insert(0,str(OLD))
import train_ocr as o
from tiny_variant import tiny_sample,mixset
from gold_specialist import gold_sample
FIELDS=('stage','level','gold')
LM_DIR=pathlib.Path('/usr/share/texmf/fonts/opentype/public/lm')
LM=[str(LM_DIR/x) for x in ('lmsans10-regular.otf','lmsans10-bold.otf','lmroman10-regular.otf','lmroman10-bold.otf')]
def dump(p,x):pathlib.Path(p).write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def to_features_native(crop,aspect):
    gray=crop.convert('L');a=np.asarray(gray)
    if min(a.shape)<2:return o.to_features(gray,aspect)
    border=np.concatenate((a[0,:],a[-1,:],a[:,0],a[:,-1]));mid=np.median(border)
    # Bright panel with dark foreground uses same positive-ink representation; dark legacy HUD unchanged.
    if mid>132 and float(np.quantile(a,.05))<mid-18:
        gray=Image.fromarray(np.uint8(255-a))
    return o.to_features(gray,aspect)
def generate_valid(rng,field):
    if field=='stage':
        s=f'{rng.integers(1,10)}-{rng.integers(1,10)}';return s,[int(s[0]),int(s[2]),o.BLANK,1]
    if field=='level':val=int(rng.choice(list(range(1,11)),p=[.09]*9+[.19]))
    else:
        if rng.random()<.28:val=int(rng.choice([0,10,11,22,33,44,55,66,77,88,99,100,101,110,111,200,222,333,555,777,999]))
        else:
            n=int(rng.choice([1,2,3],p=[.25,.43,.32]));val=int(rng.integers(0 if n==1 else 10**(n-1),10**n))
    s=str(val);ds=list(map(int,s));return s,ds+[o.BLANK]*(3-len(ds))+[1]
def sample(rng,fonts,field,stress=False):
    bad=rng.random()<(.31 if stress else .24)
    text,y=generate_valid(rng,field);valid_text=text
    corrupt=False
    if bad:
        if rng.random()<.38:corrupt=True
        else:
            invalid=['','?','x','++','|','..','l','2/3','2:4','-4','4-','-','8h']
            if field=='stage':invalid+=['33','10-10','0-2','2-0']
            if field=='level':invalid+=['0','11','15','99','100']
            text=str(rng.choice(invalid));corrupt=False
        y=[o.BLANK,o.BLANK,o.BLANK,0]
    if stress:
        gh=int(rng.choice([rng.integers(4,11),rng.integers(11,22),rng.integers(22,40)],p=[.48,.29,.23]))
        sq=float(rng.uniform(.32,1.52));light=rng.random()<.28
    else:
        gh=int(rng.choice([rng.integers(5,13),rng.integers(13,23),rng.integers(23,36)],p=[.45,.35,.20]))
        sq=float(rng.uniform(.40,1.35));light=rng.random()<.20
    aspect=float(np.clip(rng.uniform(.82,1.18)/sq,.35,3.4));p=fonts[int(rng.integers(len(fonts)))]
    if text:
        bm=o.line_bitmap(p,text);gw=max(1,round(gh*bm.width/bm.height*sq))
    else:gw=int(rng.integers(3,30));bm=Image.new('L',(gw,gh))
    sc=4;L,R,T,B=[int(rng.integers(1,8)) for _ in range(4)];W=gw+L+R+1;H=gh+T+B+1
    high=Image.new('L',(W*sc,H*sc));high.paste(bm.resize((gw*sc,gh*sc),Image.Resampling.LANCZOS),(L*sc+int(rng.integers(0,sc)),T*sc+int(rng.integers(0,sc))))
    mask=high.resize((W,H),Image.Resampling.LANCZOS);ink=np.asarray(mask,dtype=np.float32)/255
    bg=float(rng.integers(150,235) if light else rng.integers(0,85));fg=float(rng.integers(10,85) if light else rng.integers(115,256))
    a=np.full((H,W),bg,np.float32);a+=rng.uniform(-1.7,1.7)*np.arange(W)[None,:]+rng.uniform(-1.5,1.5)*np.arange(H)[:,None]
    a+=rng.normal(0,rng.uniform(0,14 if stress else 11),(H,W))
    if rng.random()<.65:
        glow=np.asarray(mask.filter(ImageFilter.GaussianBlur(float(rng.uniform(.3,1.5)))),dtype=np.float32)/255
        a+=glow*rng.uniform(2,35)*(1 if not light else -1)
    a+=ink*(fg-bg)
    # Simulated quantized block offsets and peripheral HUD edges; not an actual H264 encoding.
    if rng.random()<.60:
        block=int(rng.choice([4,8,16]));b=rng.normal(0,rng.uniform(1,13),size=(int(np.ceil(H/block)),int(np.ceil(W/block))))
        a+=np.repeat(np.repeat(b,block,0),block,1)[:H,:W]
    if rng.random()<.17:a[0,:]+=rng.uniform(25,100)*(1 if not light else -1)
    if rng.random()<.12:a[:,0]+=rng.uniform(20,80)*(1 if not light else -1)
    im=Image.fromarray(np.uint8(np.clip(a,0,255)))
    if bad and (corrupt or rng.random()<.35):
        d=ImageDraw.Draw(im);bgint=int(bg)
        if corrupt:d.rectangle((L,T,L+max(1,gw//2),T+gh),fill=bgint)
        else:
            d.rectangle((0,0,W-1,H-1),fill=bgint)
            for _ in range(int(rng.integers(2,7))):
                x1,x2=sorted(rng.integers(0,W,2));y1,y2=sorted(rng.integers(0,H,2));col=int(rng.integers(30,240))
                if rng.random()<.5:d.line((int(x1),int(y1),int(x2),int(y2)),fill=col,width=1)
                else:d.ellipse((int(x1),int(y1),int(x2),int(y2)),outline=col,width=1)
    if rng.random()<.76:im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.02,.95 if stress else .78))))
    if rng.random()<.90:
        buf=io.BytesIO();im.save(buf,'JPEG',quality=int(rng.integers(14 if stress else 20,96)));buf.seek(0);im=Image.open(buf).copy()
    x,_=to_features_native(im,aspect)
    return x,y,gh,int(light)
def dataset(n,seed,fonts,field,mode):
    rng=np.random.default_rng(seed);x=np.empty((n,o.ND),np.float32);y=np.empty((n,o.HEADS),np.int64);meta=np.zeros((n,2),np.int16)
    for i in range(n):
        if mode=='train' and field!='level' and rng.random()<.23:
            # Synthetic replay from prior generators; no real source.
            a,b=(tiny_sample(rng,fonts,'stage') if field=='stage' else gold_sample(rng,fonts));x[i],y[i]=a,b;meta[i]=[-1,0]
        else:x[i],y[i],meta[i,0],meta[i,1]=sample(rng,fonts,field,mode=='stress')
    return x,y,meta
def prior(field):
    p=OLD/('gold-variant' if field=='gold' else 'tiny-variant')/('stage-weights.npz' if field=='stage' else 'numeric-weights.npz')
    with np.load(p,allow_pickle=False) as f:return p,[f[f'p{i}'] for i in range(6)],float(f['temp']),float(f['threshold'])
def fit(initial,x,y,xv,yv,seed,epochs=18):
    rng=np.random.default_rng(seed);p=[a.copy() for a in initial];p0=[a.copy() for a in initial];m=[np.zeros_like(v) for v in p];v=[np.zeros_like(a) for a in p];step=0;best=None;bestloss=float('inf');log=[]
    for epoch in range(epochs):
      order=rng.permutation(len(x));loss=0.;lr=.00065*(1 if epoch<epochs*.65 else .35)
      for i in range(0,len(x),256):
        ids=order[i:i+256];z,cache=o.forward(x[ids],p);h0,h,h2=cache;tar=y[ids];q=softmax(z,axis=-1)
        loss-=float(np.log(np.maximum(q[np.arange(len(ids))[:,None],np.arange(o.HEADS)[None,:],tar],1e-12)).sum())
        q[np.arange(len(ids))[:,None],np.arange(o.HEADS)[None,:],tar]-=1
        dz=q.reshape(len(ids),-1)/len(ids);d2=(dz@p[4].T)*(h2>0);d1=(d2@p[2].T)*(h>0)
        grads=[h0.T@d1,d1.sum(0),h.T@d2,d2.sum(0),h2.T@dz,dz.sum(0)]
        step+=1
        for j,g in enumerate(grads):
            g+=.0003*(p[j]-p0[j]);m[j]=.9*m[j]+.1*g;v[j]=.999*v[j]+.001*g*g
            p[j]-=lr*(m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.999**step))+1e-7)
      q=softmax(o.forward(xv,p)[0],axis=-1);vl=float(-np.log(np.maximum(q[np.arange(len(xv))[:,None],np.arange(o.HEADS)[None,:],yv],1e-12)).mean())
      if vl<bestloss:bestloss=vl;best=[w.copy() for w in p]
      log.append({'epoch':epoch+1,'train_nll':loss/(len(x)*o.HEADS),'monitor_nll':vl});print(log[-1],flush=True)
    return best,log
def decoded(p,x,field,temp):
    a,s=o.decode(o.forward(x,p)[0],'stage' if field=='stage' else 'numeric',temp)
    if field=='level':
        a=[v if v is not None and 1<=int(v)<=10 else None for v in a]
        s=np.where(np.array([v is not None for v in a]),s,0.)
    return a,s
def truth(y,field):return o.strings(y,'stage' if field=='stage' else 'numeric')
def calib_stats(a,s,t):
    good=np.array([v is not None for v in a]);p=s[good];correct=np.array([v==q and q is not None for v,q in zip(a,t)],dtype=float)[good]
    bins=[];ece=0.
    for i in range(10):
        idx=(p>=i/10)&((p<(i+1)/10) if i<9 else p<=1)
        if idx.any():
            e=float(abs(p[idx].mean()-correct[idx].mean()));ece+=e*float(idx.mean());bins.append({'n':int(idx.sum()),'confidence':float(p[idx].mean()),'correct_fraction':float(correct[idx].mean())})
    return {'n':int(good.sum()),'brier':float(np.mean((p-correct)**2)) if len(p) else None,'ece':ece if len(p) else None,'bins':bins}
def run(field,n=30000,epochs=18):
    start=time.monotonic();offset=1000*FIELDS.index(field)
    seeds={k:v+offset for k,v in {'train':182003,'monitor':293009,'map':407021,'threshold':518033,'latin_stress_test':629057,'noto_fresh_test':730073,'old_renderer_test':841081,'weights':952109}.items()}
    count={'train':n,'monitor':2000,'map':5000,'threshold':5000,'latin_stress_test':6000,'noto_fresh_test':3500,'old_renderer_test':3000}
    d={}
    for k in ('train','monitor','map','threshold'):
        d[k]=dataset(count[k],seeds[k],o.TRAIN_FONTS,field,'train' if k=='train' else 'stress')
        print(field,k,'ready',round(time.monotonic()-start,2),flush=True)
    initial_path,initial,t0,th0=prior(field);p,log=fit(initial,*d['train'][:2],*d['monitor'][:2],seeds['weights'],epochs)
    xm,ym,_=d['map'];z=o.forward(xm,p)[0]
    def nll(t):
        q=softmax(z/t,axis=-1);return float(-np.log(np.maximum(q[np.arange(len(ym))[:,None],np.arange(o.HEADS)[None,:],ym],1e-12)).mean())
    temp=float(minimize_scalar(nll,bounds=(.35,5.),method='bounded').x)
    am,sm=decoded(p,xm,field,temp);tm=truth(ym,field);keep=np.array([a is not None for a in am])
    iso=IsotonicRegression(out_of_bounds='clip').fit(sm[keep],np.array([a==b and b is not None for a,b in zip(am,tm)],float)[keep])
    xt,yt,_=d['threshold'];at,st=decoded(p,xt,field,temp);tt=truth(yt,field);ct=np.where(np.array([a is not None for a in at]),iso.predict(st),0.)
    default=o.choose_threshold(at,ct,tt,target=.04);strict=o.choose_threshold(at,ct,tt,target=.01)
    np.savez_compressed(HERE/f'{field}-weights.npz',**{f'p{i}':w for i,w in enumerate(p)},temp=np.array(temp),threshold=np.array(default['threshold']),strict_threshold=np.array(strict['threshold']),map_x=iso.X_thresholds_,map_y=iso.y_thresholds_)
    def evaluate(x,y,meta):
        a,s=decoded(p,x,field,temp);c=np.where(np.array([v is not None for v in a]),iso.predict(s),0.);t=truth(y,field)
        b,sb=decoded(initial,x,field,t0)
        results={'prior_same_normalized_input':o.metrics(b,sb,t,th0),'new_default':o.metrics(a,c,t,default['threshold']),'new_strict':o.metrics(a,c,t,strict['threshold']),'raw_calibration':calib_stats(a,s,t),'mapped_calibration':calib_stats(a,c,t),'native_glyph_height_slices':{}}
        for lo,hi in [(0,8),(9,14),(15,24),(25,40)]:
            ids=np.flatnonzero((meta[:,0]>=lo)&(meta[:,0]<=hi))
            if len(ids):
                aa=[a[i] for i in ids];bb=[b[i] for i in ids];ttt=[t[i] for i in ids]
                results['native_glyph_height_slices'][f'{lo}-{hi}px']={'prior':o.metrics(bb,sb[ids],ttt,th0),'new':o.metrics(aa,c[ids],ttt,default['threshold'])}
        return results
    tests={}
    for label,fonts,mode in [('latin_stress_test',LM,'stress'),('noto_fresh_test',o.TEST_FONTS,'stress')]:
        tests[label]=evaluate(*dataset(count[label],seeds[label],fonts,field,mode))
    if field=='level':
        # level old-renderer comparison uses independent prior-like synthetic level generator, not arbitrary gold strings.
        old=dataset(count['old_renderer_test'],seeds['old_renderer_test'],o.TEST_FONTS,field,'train')
    else:
        xx,yy=mixset(count['old_renderer_test'],seeds['old_renderer_test'],o.TEST_FONTS,'stage' if field=='stage' else 'numeric');old=(xx,yy,np.full((len(xx),2),-1))
    tests['old_renderer_test']=evaluate(*old)
    report={'field':field,'scope':'Synthetic domain randomization only; no actual modern gameplay, private adapted checkpoint, or real source training. Latin Modern test fonts never used for prior/this weight fitting. Noto tests fresh seeds but previous font family observed.','prior_weights':initial_path.name,'prior_sha256':sha(initial_path),'seed_manifest':seeds,'counts':count,'epochs':epochs,'fit_log':log,'temperature':temp,'isotonic_source':'separate synthetic map seed, thresholds from separate threshold seed','default_selection':default,'strict_selection':strict,'tests':tests,'elapsed_seconds':time.monotonic()-start}
    dump(HERE/f'{field}-metrics.json',report)
    print(field,'Latin stress prior/new',tests['latin_stress_test']['prior_same_normalized_input'],tests['latin_stress_test']['new_default'],flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--samples',type=int,default=30000);a.add_argument('--epochs',type=int,default=18);args=a.parse_args()
    for field in FIELDS:run(field,args.samples,args.epochs)
