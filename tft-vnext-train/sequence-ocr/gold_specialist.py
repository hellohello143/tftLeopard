"""Separate gold-focused algorithm: subpixel renderer plus wider variable-length slot network.
All examples are generated from licensed fonts. No historical source labels or pixels read.
"""
from train_ocr import *
import train_ocr as base
from tiny_variant import mixset, tiny_sample

def gold_sample(rng,fonts):
    # Emphasize variable length and repeated digits generally, not particular known mistakes.
    if rng.random()<.20:return base.gen_sample(rng,fonts,'numeric')
    negative=rng.random()<.22
    length=int(rng.choice([1,2,3],p=[.22,.45,.33]))
    digits=[int(rng.integers(0 if length==1 else 1,10))]+[int(rng.integers(0,10)) for _ in range(length-1)]
    if length>1 and rng.random()<.25: digits[int(rng.integers(1,length))]=digits[0]
    s=''.join(map(str,digits)); y=digits+[BLANK]*(3-length)+[1]
    if negative:
        s=str(rng.choice(['','x','?','I','1-','7x','+','..','8h','1/2',s]));y=[BLANK,BLANK,BLANK,0]
    font=fonts[int(rng.integers(len(fonts)))]
    gh=int(rng.integers(5,16)); sq=float(rng.uniform(.42,.89))
    restore=float(rng.uniform(.84,1.15)/sq)
    l,r=int(rng.integers(1,5)),int(rng.integers(1,8));top,bottom=int(rng.integers(1,5)),int(rng.integers(1,5))
    if s:
        text=line_bitmap(font,s);gw=max(2,round(gh*text.width/text.height*sq))
    else:gw=int(rng.integers(3,21));text=Image.new('L',(gw,gh))
    w=gw+l+r+1;h=gh+top+bottom+1
    # Fractional native offsets before low-resolution sampling. This simulates distinct rasterization phases.
    scale=4
    high=Image.new('L',(w*scale,h*scale));m=text.resize((gw*scale,gh*scale),Image.Resampling.LANCZOS)
    high.paste(m,(l*scale+int(rng.integers(0,scale)),top*scale+int(rng.integers(0,scale))))
    mask=high.resize((w,h),Image.Resampling.LANCZOS)
    bg=float(rng.integers(2,65));fg=float(rng.integers(118,256))
    arr=np.full((h,w),bg,dtype=np.float32)
    arr+=rng.uniform(-1.8,1.8)*np.arange(w)[None,:]+rng.uniform(-1.6,1.6)*np.arange(h)[:,None]
    a=np.asarray(mask,dtype=np.float32)/255
    if rng.random()<.65:
        glow=np.asarray(mask.filter(ImageFilter.GaussianBlur(float(rng.uniform(.2,1.0)))),dtype=np.float32)/255;arr+=glow*rng.uniform(2,38)
    arr+=a*(fg-bg)+rng.normal(0,rng.uniform(0.5,13),size=(h,w))
    if rng.random()<.12:arr[0,:]+=rng.uniform(25,110)
    if rng.random()<.08:arr[:,-1]+=rng.uniform(25,95)
    im=Image.fromarray(np.uint8(np.clip(arr,0,255)))
    if negative and (str(s).isdigit() or rng.random()<.55):
        d=ImageDraw.Draw(im)
        if rng.random()<.5:d.rectangle((l,top,l+max(1,gw//2),top+gh),fill=int(bg))
        else:
            d.rectangle((l,top,l+gw,top+gh),fill=int(bg))
            for _ in range(int(rng.integers(1,5))):
                x1,x2=sorted(rng.integers(0,w,size=2));y1,y2=sorted(rng.integers(0,h,size=2))
                d.line((int(x1),int(y1),int(x2),int(y2)),fill=int(rng.integers(70,246)),width=1)
    if rng.random()<.65:im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.04,.68))))
    if rng.random()<.88:
        buf=io.BytesIO();im.save(buf,'JPEG',quality=int(rng.integers(18,94)));buf.seek(0);im=Image.open(buf).copy()
    x,_=to_features(im,restore);return x,y

def goldset(n,seed,fonts):
    rng=np.random.default_rng(seed);x=np.zeros((n,ND),np.float32);y=np.empty((n,HEADS),np.int64)
    for i in range(n):x[i],y[i]=gold_sample(rng,fonts)
    return x,y

def init_wider(rng):
    dims=[ND,256,128,HEADS*K]
    ret=[]
    for n,m in zip(dims,dims[1:]):
        ret.extend([(rng.normal(0,np.sqrt(2/n),size=(n,m))).astype('f'),np.zeros(m,dtype='f')])
    return ret

def main():
    begin=time.monotonic();outdir=HERE/'gold-variant';outdir.mkdir(exist_ok=True)
    seeds={'train':930011,'monitor':1032031,'calibration':1141013,'heldout_test':1250053,'independent_mixed_test':1360009,'weight_init':1470089}
    counts={'train':52000,'monitor':2000,'calibration':6500,'heldout_test':6000}
    d={}
    for k,v in counts.items():
        d[k]=goldset(v,seeds[k],TEST_FONTS if k=='heldout_test' else TRAIN_FONTS)
        print(k,'ready',round(time.monotonic()-begin,2),flush=True)
    base.init_model=init_wider
    p=fit(*d['train'],*d['monitor'],seeds['weight_init'],28)
    zc=forward(d['calibration'][0],p)[0];yc=d['calibration'][1]
    def nll(t):
        q=softmax(zc/t,axis=-1);return float(-np.log(np.maximum(q[np.arange(len(yc))[:,None],np.arange(HEADS)[None,:],yc],1e-12)).mean())
    temp=float(minimize_scalar(nll,bounds=(.35,5.),method='bounded').x)
    oc,sc=decode(zc,'numeric',temp);tc=strings(yc,'numeric')
    default=choose_threshold(oc,sc,tc,target=.04);strict=choose_threshold(oc,sc,tc,target=.01);thr=default['threshold']
    np.savez_compressed(outdir/'numeric-weights.npz',**{f'p{i}':w for i,w in enumerate(p)},temp=np.array(temp),threshold=np.array(thr))
    original=HERE/'tiny-variant'/'numeric-weights.npz'
    with np.load(original,allow_pickle=False) as f:
        p0=[f[f'p{i}'] for i in range(6)];t0=float(f['temp']);thr0=float(f['threshold'])
    def compare(x,y):
        a,sa=decode(forward(x,p)[0],'numeric',temp);b,sb=decode(forward(x,p0)[0],'numeric',t0);tr=strings(y,'numeric')
        agree=[v if v is not None and v==w and q>=thr and r>=thr0 else None for v,w,q,r in zip(a,b,sa,sb)]
        return {'gold_focus':metrics(a,sa,tr,thr),'gold_focus_strict':metrics(a,sa,tr,strict['threshold']),'frozen_tiny_numeric':metrics(b,sb,tr,thr0),'fixed_agreement':metrics(agree,np.array([1. if a is not None else 0 for a in agree]),tr,.5)}
    same=compare(*d['heldout_test'])
    fresh=compare(*mixset(6000,seeds['independent_mixed_test'],TEST_FONTS,'numeric'))
    report={'training':'wider 256x128 MLP and gold-specific variable lengths, repeat digits, fractional subpixel rasterization, broad/tiny compression and invalid/occluded negatives. No screenshot pixels or labels.','seeds':seeds,'counts':{**counts,'independent_mixed_test':6000},'epochs':28,'temperature':temp,'default_threshold_selection':default,'strict_threshold_selection':strict,'gold_focus_heldout_font_test':same,'fresh_original_mixed_renderer_heldout_font_test':fresh,'elapsed_seconds':time.monotonic()-begin}
    (outdir/'gold-metrics.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
