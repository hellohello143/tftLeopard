"""Small CPU-only OCR model. Training data is original procedural text, not game screenshots."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='2'
import argparse, collections, functools, hashlib, io, json, pathlib, platform, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, __version__ as pillow_version
from scipy.special import softmax
from scipy.stats import beta
from scipy.optimize import minimize_scalar

HERE=pathlib.Path(__file__).resolve().parent
FONTS={
    'dejavu':('/usr/share/fonts/truetype/dejavu',['DejaVuSans.ttf','DejaVuSans-Bold.ttf','DejaVuSerif.ttf','DejaVuSerif-Bold.ttf','DejaVuSansCondensed.ttf'],'fonts-dejavu-core','Bitstream Vera + public-domain DejaVu changes'),
    'liberation':('/usr/share/fonts/truetype/liberation',['LiberationSans-Regular.ttf','LiberationSans-Bold.ttf','LiberationSerif-Regular.ttf','LiberationSerif-Bold.ttf'],'fonts-liberation','SIL OFL 1.1'),
    'open-sans':('/usr/share/fonts/truetype/open-sans',['OpenSans-Regular.ttf','OpenSans-Semibold.ttf','OpenSans-Bold.ttf'],'fonts-open-sans','Apache-2.0'),
    'noto-held-out':('/usr/share/fonts/truetype/noto',['NotoSans-Regular.ttf','NotoSans-Bold.ttf','NotoSerif-Regular.ttf','NotoSerif-Bold.ttf'],'fonts-noto-core','SIL OFL 1.1')
}
TRAIN_FONTS=[str(pathlib.Path(d)/f) for family,(d,fs,_,_) in FONTS.items() if family!='noto-held-out' for f in fs]
TEST_FONTS=[str(pathlib.Path(d)/f) for f in FONTS['noto-held-out'][1] for d in [FONTS['noto-held-out'][0]]]
BLANK=10
# Recognizer features: two normalized ink views, native aspect and quality metadata.
HEIGHT,WIDTH=14,42
ND=2*HEIGHT*WIDTH+6
HEADS=4 # 3 digit positions followed by valid/invalid
K=11
@functools.lru_cache(maxsize=18000)
def line_bitmap(path,text):
    f=ImageFont.truetype(path,48)
    b=f.getbbox(text); im=Image.new('L',(b[2]-b[0]+6,b[3]-b[1]+6))
    ImageDraw.Draw(im).text((3-b[0],3-b[1]),text,font=f,fill=255)
    a=im.getbbox(); return im.crop(a) if a else im

def to_features(im, aspect_restore=1.):
    # Local dark-panel text only. Foreground normalization is deterministic.
    a=np.asarray(im.convert('L'),dtype=np.float32)
    lo=float(np.quantile(a,.33)); hi=float(np.quantile(a,.99))
    contrast=hi-lo
    n=np.clip((a-lo)/max(contrast,1),0,1)
    ys,xs=np.nonzero(n>.40)
    if len(xs)==0: bounds=(0,0,a.shape[1],a.shape[0])
    else: bounds=(max(0,int(xs.min())-1),max(0,int(ys.min())-1),min(a.shape[1],int(xs.max())+2),min(a.shape[0],int(ys.max())+2))
    x1,y1,x2,y2=bounds; c=n[y1:y2,x1:x2]
    w,h=x2-x1,y2-y1
    view=Image.fromarray(np.uint8(c*255)).resize((WIDTH,HEIGHT),Image.Resampling.BILINEAR)
    p=np.asarray(view,dtype=np.float32)/255
    bview=Image.fromarray(np.uint8((c>.45)*255)).resize((WIDTH,HEIGHT),Image.Resampling.BILINEAR)
    b=np.asarray(bview,dtype=np.float32)/255
    extras=np.array([min(w/h*aspect_restore,6)/4., min(h,30)/20.,min(w,40)/30.,contrast/255.,float((c>.45).mean()),min(float(np.std(c)),.5)*2],dtype=np.float32)
    return np.concatenate((p.ravel(),b.ravel(),extras)),{'native_ink_box':[x1,y1,x2,y2],'contrast':contrast,'native_crop_size':[a.shape[1],a.shape[0]]}

def gen_sample(rng,fonts,kind):
    # Start with genuine font glyph rasterization. Backgrounds and corruptions are independent procedural draws.
    bad=rng.random()<.16
    if kind=='stage':
        s=f'{rng.integers(1,10)}-{rng.integers(1,10)}'
        y=[int(s[0]),int(s[2]),BLANK,1]
        if bad:
            s=rng.choice(['','1','7-','-4','33','2/4','x-x','1:1','--','10-10','+','?'])
    else:
        length=rng.choice([1,2,3],p=[.38,.42,.20])
        s=str(rng.integers(0,10)) if length==1 else str(rng.integers(10**(length-1),10**length))
        y=list(map(int,s))+[BLANK]*(3-len(s))+[1]
        if bad:s=rng.choice(['','-','x','1-','3/4','?','x7','7h','..','l','++'])
    if bad:y=[BLANK,BLANK,BLANK,0]
    path=fonts[rng.integers(len(fonts))]
    bg=int(rng.integers(4,62)); fg=int(rng.integers(133,256)); gh=int(rng.integers(6,24))
    squeeze=float(rng.uniform(.47,1.06))
    restore=float(rng.uniform(.85,1.15)/squeeze)
    if s:
        m=line_bitmap(path,str(s));gw=max(1,round(gh*m.width/m.height*squeeze))
        m=m.resize((gw,gh),Image.Resampling.LANCZOS)
    else:
        gw=int(rng.integers(3,22));m=Image.new('L',(gw,gh))
    pw=int(rng.integers(1,5));ph=int(rng.integers(1,5))
    w=gw+2*pw; h=gh+2*ph
    mask=Image.new('L',(w,h));mask.paste(m,(pw,ph))
    # local gradients, glow, compressed streaks, slight blur and noise
    base=np.zeros((h,w),dtype=np.float32)+bg
    base+=rng.uniform(-1.4,1.4)*np.arange(w)[None,:]
    base+=rng.uniform(-1.1,1.1)*np.arange(h)[:,None]
    ink=np.asarray(mask,dtype=np.float32)/255
    if rng.random()<.5:
        glow=np.asarray(mask.filter(ImageFilter.GaussianBlur(float(rng.uniform(.35,1.0)))),dtype=np.float32)/255
        base+=glow*rng.uniform(3,35)
    base+=ink*(fg-bg)
    base+=rng.normal(0,rng.uniform(.2,10),size=(h,w))
    if rng.random()<.13:
        # Bright HUD border on a distant margin, never labelled as a digit.
        base[0,:]+=rng.uniform(20,75)
    im=Image.fromarray(np.uint8(np.clip(base,0,255)))
    if rng.random()<.6:im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.05,.72))))
    if rng.random()<.75:
        buf=io.BytesIO();im.save(buf,'JPEG',quality=int(rng.integers(22,96)));buf.seek(0)
        im=Image.open(buf).copy()
    x,_=to_features(im,aspect_restore=restore)
    return x,y

def dataset(n,seed,fonts,kind):
    rng=np.random.default_rng(seed); x=np.zeros((n,ND),dtype=np.float32);y=np.empty((n,HEADS),dtype=np.int64)
    for i in range(n):x[i],y[i]=gen_sample(rng,fonts,kind)
    return x,y

def init_model(rng):
    dims=[ND,192,96,HEADS*K]
    w=[]; b=[]
    for n,m in zip(dims,dims[1:]):
        w.append((rng.normal(0,np.sqrt(2/n),size=(n,m))).astype('f'));b.append(np.zeros(m,dtype='f'))
    return [v for pair in zip(w,b) for v in pair]

def forward(x,p,train=False,rng=None):
    h0=x
    a=h0@p[0]+p[1]; h=np.maximum(a,0)
    a2=h@p[2]+p[3]; h2=np.maximum(a2,0)
    logits=(h2@p[4]+p[5]).reshape(-1,HEADS,K)
    # Last head is binary presence. Mask the impossible classes to prevent arbitrary probabilities.
    logits[:,3,2:]=-10000
    return logits,(h0,h,h2)

def fit(x,y,xv,yv,seed,epochs):
    rng=np.random.default_rng(seed); p=init_model(rng)
    m=[np.zeros_like(v) for v in p];v=[np.zeros_like(v) for v in p];step=0
    bs=256
    best=None;bestv=float('inf')
    for epoch in range(epochs):
      order=rng.permutation(len(x)); total=0
      lr=.0020*(1. if epoch<epochs*.60 else .40 if epoch<epochs*.85 else .14)
      for i in range(0,len(x),bs):
        ids=order[i:i+bs]; z,cache=forward(x[ids],p); h0,h,h2=cache
        q=softmax(z,axis=-1); target=y[ids]
        total-=float(np.log(np.maximum(q[np.arange(len(ids))[:,None],np.arange(HEADS)[None,:],target],1e-12)).sum())
        q[np.arange(len(ids))[:,None],np.arange(HEADS)[None,:],target]-=1
        dz=q.reshape(len(ids),-1)/len(ids)
        d2=(dz@p[4].T)*(h2>0); d1=(d2@p[2].T)*(h>0)
        grads=[h0.T@d1,d1.sum(0),h.T@d2,d2.sum(0),h2.T@dz,dz.sum(0)]
        step+=1
        for j,g in enumerate(grads):
            if j%2==0:g+=.0002*p[j]
            m[j]=.9*m[j]+.1*g;v[j]=.999*v[j]+.001*g*g
            p[j]-=lr*(m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.999**step))+1e-7)
      logits,_=forward(xv,p)
      q=softmax(logits,axis=-1); losses=-np.log(np.maximum(q[np.arange(len(xv))[:,None],np.arange(HEADS)[None,:],yv],1e-12))
      loss=float(losses.mean())
      if loss<bestv:bestv=loss;best=[a.copy() for a in p]
      print(f'epoch {epoch+1}/{epochs} train_nll={total/(len(x)*HEADS):.3f} monitoring_nll={loss:.3f}',flush=True)
    return best

def decode(z,kind,temp=1):
    prob=softmax(z/temp,axis=-1); pred=prob.argmax(-1)
    out=[]; score=[]
    for p,q in zip(pred,prob):
        if p[3]!=1: out.append(None);score.append(0.);continue
        if kind=='stage':
            valid=0<p[0]<10 and 0<p[1]<10 and p[2]==BLANK
            candidate=f'{p[0]}-{p[1]}' if valid else None
        else:
            digits=list(p[:3]);count=next((i for i,d in enumerate(digits) if d==BLANK),3)
            valid=count>0 and all(d==BLANK for d in digits[count:]) and not(count>1 and digits[0]==0)
            candidate=''.join(map(str,digits[:count])) if valid else None
        out.append(candidate);score.append(float(np.prod(q[np.arange(HEADS),p])) if candidate is not None else 0.)
    return out,np.array(score)
def strings(y,kind):
    ret=[]
    for p in y:
      ret.append(None if not p[3] else (f'{p[0]}-{p[1]}' if kind=='stage' else ''.join(str(a) for a in p[:3] if a!=BLANK)))
    return ret

def choose_threshold(out,score,truth,target=.04):
    ok=np.array([a==b and b is not None for a,b in zip(out,truth)]); valid=np.array([a is not None for a in out])
    # Calibration is synthetic only; threshold survey has selection bias, report untouched test.
    best=None
    for t in np.arange(.2,.999,.01):
      accept=valid&(score>=t); n=int(accept.sum()); e=int((accept&~ok).sum())
      if n<100:continue
      bound=1.0 if e==n else float(beta.ppf(.95,e+1,n-e))
      if bound<=target:
        best={'threshold':float(t),'cal_accepted':n,'cal_errors':e,'nominal_unadjusted_upper_error':bound};break
    return best or {'threshold':1.01,'cal_accepted':0,'cal_errors':0,'nominal_unadjusted_upper_error':None}

def metrics(out,score,truth,t):
    c=collections.Counter()
    for a,s,g in zip(out,score,truth):
        c['samples']+=1;c['visible' if g is not None else 'negative']+=1
        if a is None or s<t:c['abstained_visible' if g is not None else 'abstained_negative']+=1
        elif a==g:c['accepted_correct']+=1
        else:c['accepted_wrong' if g is not None else 'false_assertion_negative']+=1
    d={k:c[k] for k in ['samples','visible','negative','abstained_visible','abstained_negative','accepted_correct','accepted_wrong','false_assertion_negative']}
    n=d['accepted_correct']+d['accepted_wrong']+d['false_assertion_negative']
    d.update(accepted=n,precision=(d['accepted_correct']/n if n else None),visible_correct_coverage=d['accepted_correct']/max(1,d['visible']))
    return d

def manifest():
    entries=[]
    for family,(directory,fonts,doc,license_) in FONTS.items():
        lic=pathlib.Path('/usr/share/doc')/doc/'copyright'
        for file in fonts:
            path=pathlib.Path(directory)/file
            entries.append({'family':family,'font_filename':file,'font_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'license':license_,'license_document_sha256':hashlib.sha256(lic.read_bytes()).hexdigest(),'use':'independent test only' if family=='noto-held-out' else 'train/monitor/cal with distinct seeds'})
    return entries

def run(kind,ntrain,epochs,output):
    output.mkdir(exist_ok=True,parents=True); start=time.monotonic()
    # Different seeds for all splits, disjoint test font families.
    offset=0 if kind=='stage' else 10000
    seeds={k:v+offset for k,v in {'train':63041,'monitor':71209,'calibration':86659,'test_heldout_font':95617,'weight_init':50113}.items()}
    count={'train':ntrain,'monitor':2000,'calibration':5000,'test_heldout_font':5000}
    print(kind,'generating',count,flush=True)
    split={}
    for s in count:
        split[s]=dataset(count[s],seeds[s],TEST_FONTS if s=='test_heldout_font' else TRAIN_FONTS,kind)
        print(s,'ready',round(time.monotonic()-start,2),'s',flush=True)
    p=fit(*split['train'],*split['monitor'],seeds['weight_init'],epochs)
    zc,_=forward(split['calibration'][0],p);yc=split['calibration'][1]
    def nll(t):
        q=softmax(zc/t,axis=-1)
        return float(-np.log(np.maximum(q[np.arange(len(yc))[:,None],np.arange(HEADS)[None,:],yc],1e-12)).mean())
    temp=float(minimize_scalar(nll,bounds=(.35,5.),method='bounded').x)
    oc,sc=decode(zc,kind,temp);tc=strings(yc,kind)
    cal=choose_threshold(oc,sc,tc);threshold=cal['threshold']
    zt,_=forward(split['test_heldout_font'][0],p);ot,st=decode(zt,kind,temp);tt=strings(split['test_heldout_font'][1],kind)
    np.savez_compressed(output/f'{kind}-weights.npz',**{f'p{i}':w for i,w in enumerate(p)},temp=np.array(temp),threshold=np.array(threshold))
    report=dict(kind=kind,counts=count,seeds=seeds,epochs=epochs,temperature=temp,threshold_selection=cal,threshold_scope='synthetic only; product of slot probabilities is an unvalidated exact-string score, not actual TFT probability',
                calibration=metrics(oc,sc,tc,threshold),heldout_font_test=metrics(ot,st,tt,threshold),
                heldout_risk_coverage=[dict(threshold=t,**metrics(ot,st,tt,t)) for t in [.2,.5,.7,.9,.95,.98,.99,threshold]],
                software={'Python':platform.python_version(),'Pillow':pillow_version,'numpy':np.__version__},elapsed_seconds=time.monotonic()-start)
    (output/f'{kind}-metrics.json').write_text(json.dumps(report,indent=2)+'\n')
    (output/'font_manifest.json').write_text(json.dumps(manifest(),indent=2)+'\n')
    print(json.dumps(report['heldout_font_test']),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--kind',choices=['stage','numeric','both'],default='both');ap.add_argument('--samples',type=int,default=38000);ap.add_argument('--epochs',type=int,default=28);ap.add_argument('--output',type=pathlib.Path,default=HERE);args=ap.parse_args()
    for k in ['stage','numeric'] if args.kind=='both' else [args.kind]:run(k,args.samples,args.epochs,args.output)
