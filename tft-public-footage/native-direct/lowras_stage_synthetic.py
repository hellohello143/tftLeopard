"""Synthetic-only stage pair recognizer for tiny 640-source glyphs.
No real screenshots or reviewer labels are used for training/calibration.
"""
from __future__ import annotations
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import io,json,math,time,collections,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from sklearn.neural_network import MLPClassifier
P=Path(__file__).resolve().parent
FONTROOT=Path('/usr/share/fonts/truetype')
TRAIN=['dejavu/DejaVuSans.ttf','dejavu/DejaVuSans-Bold.ttf','liberation/LiberationSans-Regular.ttf','liberation/LiberationSans-Bold.ttf','artifacts/carlito/Carlito_400Regular.ttf','artifacts/carlito/Carlito_700Bold.ttf','artifacts/barlow-condensed/BarlowCondensed_400Regular.ttf','artifacts/dm-sans/DMSans_400Regular.ttf']
NOVEL=['artifacts/dm-sans/DMSans_700Bold.ttf','artifacts/barlow-condensed/BarlowCondensed_700Bold.ttf','artifacts/bebas-neue/BebasNeue_400Regular.ttf']
LABELS=['unknown']+[f'{a}-{b}' for a in range(1,10) for b in range(1,10)]

def features(im):
    a=np.asarray(im.convert('L'),np.float32)/255
    if a.size==0:return np.zeros(16*32+16+32,np.float32)
    lo,hi=np.quantile(a,[.08,.96]);a=np.clip((a-lo)/max(.15,float(hi-lo)),0,1)
    q=np.asarray(Image.fromarray(np.rint(a*255).astype(np.uint8)).resize((32,16),Image.Resampling.BILINEAR),np.float32)/255
    return np.r_[q.flatten(),q.mean(0),q.mean(1)].astype(np.float32)

def source(rng,fonts,val,hard=False):
    h=int(rng.integers(5,10));f=fonts[int(rng.integers(len(fonts)))];bg=int(rng.integers(18,85));fg=int(rng.integers(max(bg+38,115),246));padx=int(rng.integers(0,3));pady=int(rng.integers(0,3));neg=val=='unknown';a,b=[str(int(x)) for x in rng.integers(1,10,2)]
    if neg:
        kind=int(rng.integers(8))
        text=[a+b+'0',a+'.'+b,a+':'+b,a+' '+b,a+'-'+b,a+'/',a,b+'-'+a+'-'+b][kind]
    else:kind=-1;text=val
    dummy=Image.new('L',(128,64));d=ImageDraw.Draw(dummy);bb=d.textbbox((0,0),text,font=f);w=max(1,bb[2]-bb[0]);hh=max(1,bb[3]-bb[1]);x=Image.new('L',(w+2,hh+2),bg);ImageDraw.Draw(x).text((1-bb[0],1-bb[1]),text,font=f,fill=fg)
    scale=float(rng.uniform(.77,1.18));small_w=max(3,round(h*x.width/x.height*scale));x=x.resize((small_w,h),Image.Resampling.LANCZOS if rng.random()<.7 else Image.Resampling.BILINEAR)
    W=small_w+padx+int(rng.integers(0,3));H=h+pady+int(rng.integers(0,3));out=Image.new('L',(max(5,W),max(5,H)),bg);out.paste(x,(padx,pady))
    if neg and kind==4:
        # Remove a substantial part of a token; clipping is not a real stage.
        cut=max(2,round(small_w*.28));out=out.crop((cut,0,out.width,out.height))
    arr=np.asarray(out,np.float32);noise=float(rng.uniform(.5,5 if not hard else 10));arr=arr+rng.normal(0,noise,arr.shape)
    if rng.random()<.35:arr+=np.linspace(float(rng.uniform(-6,6)),float(rng.uniform(-6,6)),arr.shape[1])[None,:]
    out=Image.fromarray(np.rint(np.clip(arr,0,255)).astype(np.uint8))
    if rng.random()<(0.25 if not hard else .65):out=out.filter(ImageFilter.GaussianBlur(float(rng.uniform(.15,.5))))
    if rng.random()<(0.5 if not hard else .85):
        b=io.BytesIO();out.save(b,'JPEG',quality=int(rng.integers(40 if hard else 60,91)));b.seek(0)
        with Image.open(b) as z:out=z.copy().convert('L')
    return out

def data(seed,n,files,hard=False):
    rng=np.random.default_rng(seed);fonts=[ImageFont.truetype(str(FONTROOT/f),48) for f in files];X=[];Y=[]
    for i in range(n):
        y=0 if (i%5==0) else 1+int(rng.integers(81));X.append(features(source(rng,fonts,LABELS[y],hard)));Y.append(y)
    return np.asarray(X,np.float32),np.asarray(Y,np.int64)

class Reader:
    def __init__(self,path):
        z=np.load(path,allow_pickle=False);self.ws=[z[f'w{i}'] for i in range(3)];self.bs=[z[f'b{i}'] for i in range(3)]
    def read(self,im):
        x=features(im)
        for w,b in zip(self.ws[:-1],self.bs[:-1]):x=np.maximum(0,x@w+b)
        x=x@self.ws[-1]+self.bs[-1];x=np.exp(x-x.max());x=x/x.sum();i=int(x.argmax());return LABELS[i] if i else None,float(x[i]),float(np.partition(x,-2)[-2])

def evaluate(m,x,y):
    proba=m.predict_proba(x);p=proba.argmax(axis=1);v=proba.max(axis=1);s=np.partition(proba,-2,axis=1)[:,-2];out={}
    for t in (.75,.85,.90,.95,.98):
        accepted=(p!=0)&(v>=t)&((v-s)>=.20);pos=y!=0;neg=~pos;out[str(t)]=dict(readable=int(pos.sum()),correct=int((accepted&pos&(p==y)).sum()),wrong=int((accepted&pos&(p!=y)).sum()),withheld=int((~accepted&pos).sum()),negative=int(neg.sum()),negative_false=int((accepted&neg).sum()))
    return out

def main():
    for f in TRAIN+NOVEL:assert (FONTROOT/f).is_file(),f
    x,y=data(731,18000,TRAIN);vc,vy=data(732,3000,TRAIN,True);xt,yt=data(733,3000,NOVEL,True);m=MLPClassifier(hidden_layer_sizes=(96,64),batch_size=192,max_iter=28,random_state=734,alpha=.001,learning_rate_init=.0015,early_stopping=False)
    t=time.perf_counter();m.fit(x,y);seconds=time.perf_counter()-t;assert list(m.classes_)==list(range(82))
    out=P/'private/lowras-stage-synthetic-only.npz';params={}
    for i,(w,b) in enumerate(zip(m.coefs_,m.intercepts_)):params[f'w{i}']=w.astype(np.float32);params[f'b{i}']=b.astype(np.float32)
    np.savez_compressed(out,**params);os.chmod(out,0o600);z=dict(scope='Synthetic generated fonts only; independent RNG and separate held-out font families and more compression/blur. No real screenshots in training, validation or synthetic holdout. Negative controls are generated and may be visually ambiguous at native 5-9px.',training_rows=len(y),calibration_rows=len(vy),novel_font_rows=len(yt),font_families={'train':TRAIN,'novel':NOVEL},training_seconds=seconds,weight_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),calibration=evaluate(m,vc,vy),novel_font=evaluate(m,xt,yt));print(json.dumps(z,indent=2))
if __name__=='__main__':main()
