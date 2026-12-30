"""Independent severe-native-pixel synthetic training variant and fixed broad-vs-tiny comparison."""
from train_ocr import *
# Import by name rather than modify baseline code so its published reproduction is unchanged.
import train_ocr as base
def tiny_sample(rng,fonts,kind):
    """Heavy degradation, hard blank/object/overlay/clip negatives. No footage-derived glyphs."""
    bad=rng.random()<.24
    if kind=='stage':
        s=f'{rng.integers(1,10)}-{rng.integers(1,10)}'
        y=[int(s[0]),int(s[2]),BLANK,1]
        if bad:s=str(rng.choice(['','1','7-','-4','33','2/4','x-x','1:1','--','10-10','+','?',s]))
    else:
        length=rng.choice([1,2,3],p=[.36,.47,.17])
        s=str(rng.integers(0,10)) if length==1 else str(rng.integers(10**(length-1),10**length))
        y=list(map(int,s))+[BLANK]*(3-len(s))+[1]
        if bad:s=str(rng.choice(['','-','x','1-','3/4','?','x7','7h','..','l','++',s]))
    if bad:y=[BLANK,BLANK,BLANK,0]
    font=fonts[int(rng.integers(len(fonts)))]
    glyph_h=int(rng.integers(5,13))
    squeeze=float(rng.uniform(.40,.82))
    restore=float(rng.uniform(.86,1.12)/squeeze)
    if s:
        m=line_bitmap(font,s)
        glyph_w=max(1,round(glyph_h*m.width/m.height*squeeze))
        m=m.resize((glyph_w,glyph_h),rng.choice([Image.Resampling.LANCZOS,Image.Resampling.BILINEAR,Image.Resampling.BICUBIC]))
    else:
        glyph_w=int(rng.integers(3,19));m=Image.new('L',(glyph_w,glyph_h))
    # Uneven padding and subpixel jitter; random feature strokes near the edge and on blanks.
    l,r=int(rng.integers(1,6)),int(rng.integers(1,7));top,bottom=int(rng.integers(1,5)),int(rng.integers(1,5))
    w=glyph_w+l+r;h=glyph_h+top+bottom
    mask=Image.new('L',(w,h));mask.paste(m,(l,top));bg=float(rng.integers(0,72));fg=float(rng.integers(120,256))
    arr=np.zeros((h,w),dtype=np.float32)+bg
    arr+=rng.uniform(-1.8,1.8)*np.arange(w)[None,:]
    arr+=rng.uniform(-1.5,1.5)*np.arange(h)[:,None]
    a=np.asarray(mask,dtype=np.float32)/255
    if rng.random()<.6:
        glow=np.asarray(mask.filter(ImageFilter.GaussianBlur(float(rng.uniform(.2,.9)))),dtype=np.float32)/255
        arr+=glow*rng.uniform(4,30)
    arr+=a*(fg-bg)+rng.normal(0,rng.uniform(1,13),size=(h,w))
    if rng.random()<.14:arr[0,:]+=rng.uniform(30,125)
    if rng.random()<.10:arr[:,0]+=rng.uniform(20,95)
    im=Image.fromarray(np.uint8(np.clip(arr,0,255)))
    if bad and (str(s).replace('-', '').isdigit() and ('-' in str(s) if kind=='stage' else True) or rng.random()<.62):
        # Deliberate invalid or hidden evidence. A clear complete valid string is never labelled invalid.
        draw=ImageDraw.Draw(im)
        if rng.random()<.5:
            cut=int(rng.integers(max(1,glyph_w//2),glyph_w+1))
            draw.rectangle((l,top,l+cut-1,top+glyph_h-1),fill=int(bg))
        else:
            draw.rectangle((max(0,l-1),max(0,top-1),min(w-1,l+glyph_w),min(h-1,top+glyph_h)),fill=int(bg))
            for _ in range(int(rng.integers(1,5))):
                x1,x2=sorted(rng.integers(0,w,size=2));y1,y2=sorted(rng.integers(0,h,size=2))
                val=int(rng.integers(80,245))
                if rng.random()<.5:draw.line((int(x1),int(y1),int(x2),int(y2)),fill=val,width=1)
                else:draw.ellipse((int(x1),int(y1),int(x2),int(y2)),outline=val,width=1)
    if rng.random()<.68:im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.05,.65))))
    if rng.random()<.91:
        buf=io.BytesIO();im.save(buf,'JPEG',quality=int(rng.integers(18,90)));buf.seek(0);im=Image.open(buf).copy()
    x,_=to_features(im,restore)
    return x,y

def mixset(n,seed,fonts,kind,tiny_weight=.72):
    rng=np.random.default_rng(seed);x=np.zeros((n,ND),np.float32);y=np.empty((n,HEADS),np.int64)
    for i in range(n):x[i],y[i]=(tiny_sample if rng.random()<tiny_weight else base.gen_sample)(rng,fonts,kind)
    return x,y

def train(kind,n=48000,epochs=28):
    start=time.monotonic();output=HERE/'tiny-variant';output.mkdir(exist_ok=True)
    offset=0 if kind=='stage' else 1000
    seeds={k:v+offset for k,v in {'train':171019,'monitor':289037,'calibration':396019,'heldout_test':476897,'weight_init':518953}.items()}
    sizes={'train':n,'monitor':2000,'calibration':6500,'heldout_test':6000}
    d={}
    for k,v in sizes.items():
        d[k]=mixset(v,seeds[k],TEST_FONTS if k=='heldout_test' else TRAIN_FONTS,kind)
        print(kind,k,'ready',round(time.monotonic()-start,2),flush=True)
    p=fit(*d['train'],*d['monitor'],seeds['weight_init'],epochs)
    zc=forward(d['calibration'][0],p)[0];yc=d['calibration'][1]
    def nll(t):
        q=softmax(zc/t,axis=-1); return float(-np.log(np.maximum(q[np.arange(len(yc))[:,None],np.arange(HEADS)[None,:],yc],1e-12)).mean())
    temp=float(minimize_scalar(nll,bounds=(.35,5.),method='bounded').x)
    oc,sc=decode(zc,kind,temp);tc=strings(yc,kind);cal=choose_threshold(oc,sc,tc);thr=cal['threshold']
    np.savez_compressed(output/f'{kind}-weights.npz',**{f'p{i}':w for i,w in enumerate(p)},temp=np.array(temp),threshold=np.array(thr))
    zt=forward(d['heldout_test'][0],p)[0];ot,st=decode(zt,kind,temp);tt=strings(d['heldout_test'][1],kind)
    test=metrics(ot,st,tt,thr)
    with np.load(HERE/f'{kind}-weights.npz',allow_pickle=False) as f:
        p0=[f[f'p{i}'] for i in range(6)];t0=float(f['temp']);th0=float(f['threshold'])
    ob,sb=decode(forward(d['heldout_test'][0],p0)[0],kind,t0)
    agree=[a if a is not None and a==b and x>=thr and y>=th0 else None for a,b,x,y in zip(ot,ob,st,sb)]
    consensus=metrics(agree,np.array([1. if a is not None else 0. for a in agree]),tt,.5)
    report={'kind':kind,'training':'72% tiny/heavy random generator, 28% broad generator; negative clipping/object shapes; generated from local licensed fonts only','seeds':seeds,'counts':sizes,'epochs':epochs,'temperature':temp,'threshold_selection':cal,
            'calibration':metrics(oc,sc,tc,thr),'heldout_mixed_noto_font_test':test,
            'frozen_broad_model_same_untouched_test':metrics(ob,sb,tt,th0),
            'fixed_model_agreement_same_holdout':consensus,'elapsed_seconds':time.monotonic()-start}
    (output/f'{kind}-metrics.json').write_text(json.dumps(report,indent=2)+'\n')
    print(kind,'test tiny vs unchanged broad',test,report['frozen_broad_model_same_untouched_test'],flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--samples',type=int,default=48000);ap.add_argument('--epochs',type=int,default=28); args=ap.parse_args()
    for mode in ['stage','numeric']:train(mode,args.samples,args.epochs)
