"""All patch training pixels are freshly generated geometric shapes, not source-derived."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import precision_recall_fscore_support
import joblib
from verifier import features
def patch(rng,pos):
    base=rng.integers(14,180,(3,)).astype(float);z=rng.normal(0,13,(7,10)).astype(np.float32);z=np.array(Image.fromarray(z).resize((64,52),Image.Resampling.BICUBIC));rgb=np.clip(base[None,None,:]+z[:,:,None]+rng.normal(0,rng.uniform(2,14),(52,64,3)),0,255).astype(np.uint8);im=Image.fromarray(rgb);d=ImageDraw.Draw(im);x,y=32,10
    col=lambda:tuple(rng.integers(0,235,3).tolist())
    if pos or rng.random()<.55:
        cx=x+int(rng.integers(-4,5));bw=int(rng.integers(11,33));hh=int(rng.integers(12,37));top=y+int(rng.integers(2,9));d.ellipse((cx-bw//2,top,cx+bw//2,top+hh),fill=col(),outline=col())
        for _ in range(8):d.line((cx+int(rng.integers(-bw//2,bw//2+1)),top+int(rng.integers(0,hh)),cx+int(rng.integers(-bw//2,bw//2+1)),top+int(rng.integers(0,hh))),fill=col())
    hue=tuple((rng.integers(0,85),rng.integers(100,240),rng.integers(0,90))) if rng.random()<.55 else tuple((rng.integers(115,240),rng.integers(0,85),rng.integers(0,90)))
    width=int(rng.integers(15,31) if pos else rng.integers(4,55));left=x-width//2;thick=int(rng.integers(1,3) if pos else rng.integers(1,8))
    if pos or rng.random()<.25:
        cv=rng.integers(2,65,3);d.rectangle((left-1,y-int(rng.integers(1,3)),left+width+2,y+thick+int(rng.integers(1,3))),fill=tuple(cv.tolist()))
    jitter=0 if pos else int(rng.integers(-4,5));d.line((left,y,left+width,y+jitter),fill=hue,width=thick)
    if rng.random()<.5:im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.15,.9))))
    arr=np.array(im);return features(arr,x+int(rng.integers(-3,4)),y+int(rng.integers(-1,2)))
def data(seed,n):
    rng=np.random.default_rng(seed);ys=rng.integers(0,2,n);return np.stack([patch(rng,b) for b in ys]),ys
def run(artifact,report,n):
    x,y=data(2701,n);cx,cy=data(2702,900);tx,ty=data(2703,900)
    m=ExtraTreesClassifier(n_estimators=60,min_samples_leaf=5,n_jobs=1,random_state=45).fit(x,y);cut=float(np.quantile(m.predict_proba(cx[cy==1])[:,1],.05));hits=m.predict_proba(tx)[:,1]>=cut;p,r,f,_=precision_recall_fscore_support(ty,hits,average='binary')
    joblib.dump({'model':m,'threshold':cut},artifact);report.write_text(json.dumps(dict(training=n,calibration=900,test=900,scope='Original generated patches only. Candidate-classification metrics here cannot estimate real-game body localization.',calibration_retention_target=.95,threshold=cut,procedural_precision=p,procedural_recall=r,procedural_f1=f),indent=2));print(report.read_text())
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('artifact',type=Path);a.add_argument('report',type=Path);a.add_argument('--count',type=int,default=3000);v=a.parse_args();run(v.artifact,v.report,v.count)
