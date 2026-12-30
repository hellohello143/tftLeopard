"""Synthetic-only tiny single digit model: shape-normalized native glyph crop.
No real screenshot fitting. Whole-token stage use requires source separator.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import collections,hashlib,io,json,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from sklearn.neural_network import MLPClassifier
from lowras_stage_synthetic import TRAIN,NOVEL,FONTROOT,P

def feat(im):
    a=np.asarray(im.convert('L'),np.float32)/255;lo,hi=np.quantile(a,[.08,.97]);a=np.clip((a-lo)/max(.15,float(hi-lo)),0,1);m=a>=.35;yy,xx=np.where(m)
    if len(yy):a=a[max(0,yy.min()-1):min(a.shape[0],yy.max()+2),max(0,xx.min()-1):min(a.shape[1],xx.max()+2)]
    h,w=a.shape;im=Image.fromarray(np.rint(a*255).astype(np.uint8));s=min(12/max(1,w),16/max(1,h));z=im.resize((max(1,round(w*s)),max(1,round(h*s))),Image.Resampling.BILINEAR);out=Image.new('L',(16,20));out.paste(z,((16-z.width)//2,(20-z.height)//2));a=np.asarray(out,np.float32)/255
    return np.r_[a.flatten(),a.mean(0),a.mean(1),float(w/max(1,h))].astype(np.float32)

def sample(rng,fonts,y,hard):
    f=fonts[int(rng.integers(len(fonts)))];x='0123456789'[y] if y else str(rng.choice(['-',':','.','X','8','2','3','6','9']));bg=int(rng.integers(18,75));fg=int(rng.integers(max(100,bg+40),245));d=ImageDraw.Draw(Image.new('L',(100,80)));bb=d.textbbox((0,0),x,font=f);w=bb[2]-bb[0];h=bb[3]-bb[1];z=Image.new('L',(max(1,w+1),max(1,h+1)),bg);ImageDraw.Draw(z).text((-bb[0],-bb[1]),x,font=f,fill=fg);height=int(rng.integers(3 if not y else 5,10));width=max(1,round(height*z.width/z.height*rng.uniform(.74,1.18)));z=z.resize((width,height),Image.Resampling.LANCZOS);left=int(rng.integers(0,2));top=int(rng.integers(0,2));out=Image.new('L',(width+left+int(rng.integers(0,2)),height+top+int(rng.integers(0,2))),bg);out.paste(z,(left,top))
    if y==0 and x.isdigit():
        # An incomplete digit fragment must not be accepted as a full glyph.
        if rng.random()<.5:out=out.crop((min(out.width-1,max(1,width//3)),0,out.width,out.height))
        else:out=out.crop((0,0,out.width,max(1,height//2)))
    a=np.asarray(out,np.float32)+rng.normal(0,rng.uniform(.5,10 if hard else 5),np.asarray(out).shape);out=Image.fromarray(np.rint(np.clip(a,0,255)).astype(np.uint8))
    if rng.random()<.4:out=out.filter(ImageFilter.GaussianBlur(rng.uniform(.1,.5)))
    if rng.random()<.5:
        b=io.BytesIO();out.save(b,'JPEG',quality=int(rng.integers(40 if hard else 60,91)));b.seek(0)
        with Image.open(b) as a:out=a.copy().convert('L')
    return out

def data(seed,n,ff,hard=False):
    rng=np.random.default_rng(seed);fonts=[ImageFont.truetype(str(FONTROOT/f),48) for f in ff];x=[];y=[]
    for i in range(n):
        label=0 if i%6==0 else int(rng.integers(1,10));x.append(feat(sample(rng,fonts,label,hard)));y.append(label)
    return np.asarray(x,np.float32),np.asarray(y,np.int64)

class Reader:
    def __init__(self,p):
        z=np.load(p,allow_pickle=False);self.ws=[z[f'w{i}'] for i in range(3)];self.bs=[z[f'b{i}'] for i in range(3)]
    def read(self,im):
        x=feat(im)
        for w,b in zip(self.ws[:-1],self.bs[:-1]):x=np.maximum(0,x@w+b)
        x=x@self.ws[-1]+self.bs[-1];x=np.exp(x-x.max());x=x/x.sum();i=int(x.argmax());return i if i else None,float(x[i]),float(np.partition(x,-2)[-2])

def ev(m,x,y):
    p=m.predict_proba(x);label=p.argmax(1);score=p.max(1);second=np.partition(p,-2,axis=1)[:,-2];out={}
    for t in (.75,.85,.90,.95,.98):
        ok=(label!=0)&(score>=t)&((score-second)>=.20);truth=y!=0;out[str(t)]=dict(readable=int(truth.sum()),correct=int((ok&truth&(label==y)).sum()),wrong=int((ok&truth&(label!=y)).sum()),withheld=int((~ok&truth).sum()),negative=int((~truth).sum()),negative_false=int((ok&~truth).sum()))
    return out

def main():
    x,y=data(950,18000,TRAIN);c,cy=data(951,3000,TRAIN,True);z,zy=data(952,3000,NOVEL,True);m=MLPClassifier(hidden_layer_sizes=(64,32),batch_size=192,max_iter=28,alpha=.001,random_state=953,learning_rate_init=.0015);t=time.perf_counter();m.fit(x,y);elapsed=time.perf_counter()-t;assert list(m.classes_)==list(range(10));o=P/'private/lowras-digit-synthetic-only.npz';ps={}
    for i,(w,b) in enumerate(zip(m.coefs_,m.intercepts_)):ps[f'w{i}']=w.astype(np.float32);ps[f'b{i}']=b.astype(np.float32)
    np.savez_compressed(o,**ps);os.chmod(o,0o600);print(json.dumps(dict(scope='Separate synthetic-only 3–9px digit/partial fragments; distinct RNG and held-out font styles, some negative fragment shapes inherently ambiguous. Not real stage or full-frame accuracy.',train_rows=len(y),cal_rows=len(cy),novel_rows=len(zy),weight_sha256=hashlib.sha256(o.read_bytes()).hexdigest(),training_seconds=elapsed,calibration=ev(m,c,cy),novel_font=ev(m,z,zy)),indent=2))
if __name__=='__main__':main()
