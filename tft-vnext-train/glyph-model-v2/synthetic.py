"""Independent synthetic training, calibration and held-out font testing. No gameplay data loaded."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="1";os.environ["OMP_NUM_THREADS"]="1";os.environ["MKL_NUM_THREADS"]="1"
import io,time,hashlib,json,math,sys,platform,random
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from sklearn.svm import LinearSVC
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
import sklearn,scipy,joblib
import glyph_model as gm

ROOT=Path(__file__).resolve().parent
SPLITS={
 "train": (31337,[("/usr/share/fonts/truetype/dejavu/"+x,"fonts-dejavu-core") for x in ["DejaVuSans.ttf","DejaVuSans-Bold.ttf","DejaVuSansMono.ttf","DejaVuSansCondensed.ttf","DejaVuSerif.ttf","DejaVuSerif-Bold.ttf"]]+[("/usr/share/fonts/truetype/liberation/"+x,"fonts-liberation") for x in ["LiberationSans-Regular.ttf","LiberationSans-Bold.ttf","LiberationSerif-Regular.ttf","LiberationMono-Regular.ttf"]]),
 "glyph_cal": (82231,[("/usr/share/fonts/truetype/noto/"+x,"fonts-noto-core") for x in ["NotoSans-Regular.ttf","NotoSans-Bold.ttf","NotoSerif-Regular.ttf"]]),
 "sequence_cal": (92231,[("/usr/share/fonts/truetype/noto/"+x,"fonts-noto-core") for x in ["NotoSans-Regular.ttf","NotoSans-Bold.ttf","NotoSerif-Regular.ttf"]]),
 "test": (19477,[("/usr/share/fonts/truetype/open-sans/"+x,"fonts-open-sans") for x in ["OpenSans-Regular.ttf","OpenSans-Bold.ttf","OpenSans-Semibold.ttf","OpenSans-CondBold.ttf","OpenSans-Light.ttf"]])
}
S=5
@lru_cache(maxsize=384)
def font(path,size):return ImageFont.truetype(path,size)

def render(rng,text,paths,isolated=False,negative=False,with_boxes=False):
    # Render original generic glyphs; deliberately no game-specific art, colors are randomized.
    path=paths[int(rng.integers(len(paths)))][0]
    size=int(rng.integers(7,19))*S
    f=font(path,size)
    b=f.getbbox(text) if text else (0,0,0,0)
    tw,th=max(2,b[2]-b[0]),max(2,b[3]-b[1])
    mask=Image.new("L",(tw+4*S,th+4*S));d=ImageDraw.Draw(mask)
    if text:d.text((2*S-b[0],2*S-b[1]),text,font=f,fill=255)
    chars=[]
    if with_boxes and text:
        for i,ch in enumerate(text):
            m=Image.new("L",mask.size)
            ImageDraw.Draw(m).text((2*S-b[0]+f.getlength(text[:i]),2*S-b[1]),ch,font=f,fill=255)
            chars.append(m)
    box=mask.getbbox()
    if box:
        mask=mask.crop(box)
        chars=[m.crop(box) for m in chars]
    stretch=float(rng.uniform(.74,1.28))
    mask=mask.resize((max(2,round(mask.width*stretch)),max(2,mask.height)),Image.Resampling.BICUBIC)
    chars=[m.resize(mask.size,Image.Resampling.BICUBIC) for m in chars]
    if text and rng.random()<.3:
        angle=float(rng.uniform(-7,7))
        mask=mask.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        chars=[m.rotate(angle,Image.Resampling.BICUBIC,expand=True) for m in chars]
    # Sample native dimensions explicitly. Text-only isolated crops often only 4–12 pixels tall.
    native=max(3,int(rng.integers(5,13)))
    if text=="-":native=max(2,int(rng.integers(2,4)))
    if not text:native=int(rng.integers(5,12))
    target_h=native*S;target_w=max(S,round(mask.width*target_h/max(1,mask.height)))
    target_w=min(target_w,42*S)
    mask=mask.resize((target_w,target_h),Image.Resampling.BICUBIC)
    chars=[m.resize(mask.size,Image.Resampling.BICUBIC) for m in chars]
    px=int(rng.integers(0,3));py=int(rng.integers(0,3))
    if isolated:
        W=target_w+(2*px+1)*S; H=target_h+(2*py+1)*S
    else:
        W=max(target_w+(2*px+1)*S,int(rng.integers(17,31))*S)
        H=max(target_h+(2*py+1)*S,int(rng.integers(14,23))*S)
    W=min(W,49*S);H=min(H,29*S)
    canvas=Image.new("L",(W,H));mx=max(0,(W-target_w)//2+int(rng.integers(-S,S+1)));my=max(0,(H-target_h)//2+int(rng.integers(-S,S+1)))
    canvas.paste(mask,(mx,my))
    bounds=[]
    if with_boxes:
        for m in chars:
            ch_canvas=Image.new("L",(W,H));ch_canvas.paste(m,(mx,my))
            ch_native=ch_canvas.resize((max(3,W//S),max(3,H//S)),Image.Resampling.LANCZOS)
            x=np.asarray(ch_native)
            yy,xx=np.where(x>40)
            bounds.append((int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)) if len(xx) else None)
    # Heterogeneous gradient/noise backgrounds, corner accent and unrelated line fragments.
    bg=float(rng.uniform(5,102));gx=float(rng.uniform(-24,24));gy=float(rng.uniform(-24,24))
    xx=np.linspace(-1,1,W)[None,:];yy=np.linspace(-1,1,H)[:,None]
    back=np.clip(bg+gx*xx+gy*yy+rng.normal(0,rng.uniform(0,8),(H,W)),0,180)
    if rng.random()<.26:
        pos=int(rng.integers(H));back[max(0,pos-S):min(H,pos+S),:]+=float(rng.uniform(-22,30))
    if rng.random()<.30:
        pos=int(rng.integers(W));back[:,max(0,pos-S):min(W,pos+S)]+=float(rng.uniform(-20,35))
    m=np.asarray(canvas,np.float32)/255
    if rng.random()<.40:
        glow=np.asarray(canvas.filter(ImageFilter.GaussianBlur(float(rng.uniform(1.3,4.8)))),np.float32)/255
        back=np.clip(back+glow*float(rng.uniform(12,45)),0,200)
    # hard negatives include geometric marks even when no text is placed
    if not text and rng.random()<.8:
        geom=Image.new("L",(W,H));g=ImageDraw.Draw(geom)
        x=int(rng.integers(max(1,W//2)));y=int(rng.integers(max(1,H//2)))
        ww=int(rng.integers(S,max(S+1,W//2)));hh=int(rng.integers(S,max(S+1,H//2)))
        if rng.random()<.5:g.rectangle([x,y,min(W-1,x+ww),min(H-1,y+hh)],outline=int(rng.integers(80,255)),width=max(1,int(rng.integers(1,S))))
        else:g.line([x,y,min(W-1,x+ww),min(H-1,y+hh)],fill=int(rng.integers(80,255)),width=int(rng.integers(1,S)))
        m=np.asarray(geom,np.float32)/255
    fg=float(rng.uniform(max(95,bg+25),255))
    rgb=np.clip((back*(1-m)+fg*m),0,255)
    channels=np.stack([np.clip(rgb+float(rng.uniform(-15,15)),0,255) for _ in range(3)],-1)
    im=Image.fromarray(np.uint8(channels)).resize((max(3,W//S),max(3,H//S)),Image.Resampling.LANCZOS)
    if rng.random()<.35:im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.12,.65))))
    if rng.random()<.5:
        b=io.BytesIO();im.save(b,format="JPEG",quality=int(rng.integers(28,96)),subsampling=int(rng.integers(0,3)))
        im=Image.open(io.BytesIO(b.getvalue())).convert("RGB")
    return (im,bounds) if with_boxes else im

def make_isolated(rng,label,paths):
    text=label if label!="!" else str(rng.choice(["","O","I","l","S","B","Z","A","?","x","=","+","/","%","11","13","::",".","(",")","*"]))
    im=render(rng,text,paths,isolated=True,negative=(label=="!"))
    prep=gm.prep(im)
    if prep is None:return gm.feature(np.zeros((6,6),np.float32))
    t=float(rng.uniform(.36,.75));mask=prep>=t
    yy,xx=np.nonzero(mask)
    if not len(yy):return gm.feature(prep)
    j=int(rng.integers(0,3))
    return gm.feature(prep[max(0,yy.min()-j):min(prep.shape[0],yy.max()+j+1),max(0,xx.min()-j):min(prep.shape[1],xx.max()+j+1)])

def glyph_set(split,n):
    seed,paths=SPLITS[split];rng=np.random.default_rng(seed);X=[];Y=[]
    for label in gm.ALPHABET:
        num=n*2 if label=="!" else n
        for i in range(num):X.append(make_isolated(rng,label,paths));Y.append(label)
    ix=rng.permutation(len(Y))
    return np.asarray(X,np.float32)[ix],np.asarray(Y)[ix]

def sequence_set(split,n):
    seed,paths=SPLITS[split];rng=np.random.default_rng(seed)
    for field in gm.GRAMMAR:
        for i in range(n):
            # 25% unknown/invalid/no visible text. Grammar constraints alone cannot select labels.
            unknown=(i%4==0)
            if unknown:
                text=str(rng.choice(["","O","IO","X","Lv","$","?","-","II","S","A","1/2","??","--"]))
                truth=None
            elif field=="phase.round_raw":
                text=f"{rng.integers(1,10)}-{rng.integers(1,10)}";truth=text
            elif field=="lobby.level":
                text=str(rng.integers(1,11));truth=int(text)
            else:
                length=int(rng.integers(1,4));value=int(rng.integers(0 if length==1 else 10**(length-1),10**length));text=str(value);truth=value
            yield field,truth,render(rng,text,paths)

def score(records,thresholds):
    result={}
    for field in gm.GRAMMAR:
        rr=[r for r in records if r['field']==field]; a=[r for r in rr if r['candidate'] is not None and r['score']>=thresholds[field]]
        visible=[r for r in rr if r['truth'] is not None]; hidden=[r for r in rr if r['truth'] is None]
        right=sum(r['truth']==r['candidate'] for r in a if r['truth'] is not None)
        false_unknown=sum(r['truth'] is None for r in a); wrong=len(a)-right-false_unknown
        result[field]={"total":len(rr),"visible":len(visible),"hidden":len(hidden),"accepted":len(a),"correct":right,"wrong_visible":wrong,"false_unknown":false_unknown,
          "visible_coverage":(len(a)-false_unknown)/max(1,len(visible)),"accepted_precision":right/max(1,len(a)) if a else None,"visible_accuracy":right/max(1,len(visible))}
    return result

def run_sequences(split,n,w):
    out=[]
    for field,truth,img in sequence_set(split,n):
        d=gm.infer_raw(img,field,w)
        out.append({"field":field,"truth":truth,"candidate":d["value"],"score":d["score"],"reason":d["reason"]})
    return out

def manifest():
    hashes=[]
    for split,(seed,paths) in SPLITS.items():
        for path,pkg in paths:
            p=Path(path);lic=Path("/usr/share/doc")/pkg/"copyright"
            hashes.append({"split":split,"seed":seed,"font_path":path,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"license_path":str(lic),"license_sha256":hashlib.sha256(lic.read_bytes()).hexdigest(),"package":pkg})
    return hashes

def main():
    start=time.monotonic()
    X,Y=glyph_set("train",1000);print("train samples",len(Y),X.shape,flush=True)
    cls=LinearSVC(C=.35,dual=False,max_iter=4000,random_state=31337)
    cls.fit(X,Y)
    C,D=glyph_set("glyph_cal",230);print("calibration glyphs",len(D),flush=True)
    cal=LogisticRegression(C=.7,max_iter=400,random_state=82231).fit(cls.decision_function(C),D)
    w={"classifier":cls,"calibrator":cal,"thresholds":{},"version":"1.0", "source_scope":"original generic rendered glyphs only"}
    # independent, synthetic whole-token calibration sets threshold; no historical frames read.
    rec=run_sequences("sequence_cal",320,w)
    bounds={}
    for field in gm.GRAMMAR:
        fr=[x for x in rec if x['field']==field]
        possible=sorted(set([.70,.75,.80,.85,.90,.95,.99]+[float(r['score']) for r in fr if r["candidate"] is not None]))
        good=[]
        for th in possible:
            acc=[r for r in fr if r['candidate'] is not None and r['score']>=th]
            correct=sum(r["candidate"]==r["truth"] and r["truth"] is not None for r in acc)
            if len(acc)>=15 and correct/len(acc)>=.98 and not any(r["truth"] is None for r in acc):good.append((correct,len(acc),-th))
        bounds[field]=-max(good)[2] if good else float("inf")
    w["thresholds"]=bounds
    joblib.dump(w,ROOT/"weights.joblib",compress=3)
    print("weights frozen",bounds,flush=True)
    # Disjoint held-out font family and RNG, generated only after weights are frozen.
    T,L=glyph_set("test",230)
    pred=cal.predict(cls.decision_function(T))
    te=run_sequences("test",320,w)
    metrics={"status":"trained on synthetic glyphs; no real footage train/tuning","train_glyph_samples":len(Y),"glyph_cal_samples":len(D),"test_glyph_samples":len(L),
      "heldout_glyph_accuracy":float((pred==L).mean()),"heldout_glyph_by_class":{k:float((pred[L==k]==L[L==k]).mean()) for k in gm.ALPHABET},
      "heldout_glyph_confusion":confusion_matrix(L,pred,labels=gm.ALPHABET).tolist(),"class_order":gm.ALPHABET,
      "sequence_calibration":score(rec,bounds),"sequence_holdout":score(te,bounds),"thresholds":{k:(v if math.isfinite(v) else None) for k,v in bounds.items()},
      "threshold_rule":"maximize correct accepted on synthetic sequence calibration with >=98% accepted precision, no false unknown, >=15 accepted; otherwise abstain all",
      "elapsed_sec":time.monotonic()-start,"versions":{"python":sys.version,"sklearn":sklearn.__version__,"scipy":scipy.__version__,"numpy":np.__version__,"pillow":Image.__version__},"weights_sha256":hashlib.sha256((ROOT/"weights.joblib").read_bytes()).hexdigest()}
    (ROOT/"synthetic-metrics.json").write_text(json.dumps(metrics,indent=2,allow_nan=False))
    (ROOT/"font-manifest.json").write_text(json.dumps(manifest(),indent=2))
    (ROOT/"synthetic-calibration-results.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    (ROOT/"synthetic-holdout-results.json").write_text(json.dumps(te,indent=2,allow_nan=False))
    print(json.dumps({k:metrics[k] for k in ["elapsed_sec","heldout_glyph_accuracy","sequence_holdout","thresholds"]},indent=2),flush=True)
if __name__=="__main__":main()
