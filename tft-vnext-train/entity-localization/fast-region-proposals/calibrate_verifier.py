"""Train/calibrate an optional marker verifier exclusively on procedural proxy scenes."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
import joblib
from sklearn.ensemble import ExtraTreesClassifier
from body_verifier import features
from proposals import ious
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'native-body-v3/code'))
from generate import make
def data(seeds,profile):
    xs=[];ys=[]
    for seed in seeds:
        rgb,gt=make(seed,profile,size=(640,360));im=Image.fromarray(rgb);rng=np.random.default_rng(seed+3351);bs=[];ls=[]
        for box in gt:
            x,y,u,v=box;w=u-x;h=v-y
            for j in range(4):
                # Matched boxes include centered and imperfect placements.
                ww=max(5,w*rng.uniform(.75,1.33));hh=max(6,h*rng.uniform(.75,1.33))
                cx=(x+u)/2+rng.uniform(-.18,.18)*w;cy=(y+v)/2+rng.uniform(-.17,.17)*h
                b=[max(0,round(cx-ww/2)),max(0,round(cy-hh/2)),min(im.width,round(cx+ww/2)),min(im.height,round(cy+hh/2))]
                if ious(b,gt).max()>=.5:bs.append(b);ls.append(1)
            for j in range(6):
                if j<3:
                    cx=(x+u)/2+rng.uniform(-1.35,1.35)*w;cy=(y+v)/2+rng.uniform(-1.35,1.35)*h
                else:
                    cx=rng.uniform(w/2,im.width-w/2);cy=rng.uniform(h/2,im.height-h/2)
                b=[max(0,round(cx-w/2)),max(0,round(cy-h/2)),min(im.width,round(cx+w/2)),min(im.height,round(cy+h/2))]
                if b[2]-b[0]>3 and b[3]-b[1]>4 and ious(b,gt).max()<.2:bs.append(b);ls.append(0)
        xs.append(features(im,bs));ys.extend(ls)
    return np.concatenate(xs),np.array(ys)
def main(out,report):
    xt,yt=data(range(15400,15460),'train');xc,yc=data(range(16400,16415),'challenge');xv,yv=data(range(17400,17415),'challenge')
    m=ExtraTreesClassifier(n_estimators=72,min_samples_leaf=3,max_depth=12,max_features=.65,random_state=1024,n_jobs=1).fit(xt,yt)
    s=m.predict_proba(xc)[:,1]
    threshold=float(np.quantile(s[yc==1],.03,method='lower'))
    def rates(y,s):
        return {'boxes':len(y),'positives':int(y.sum()),'negatives':int((y==0).sum()),'retained_positive':int(((s>=threshold)&(y==1)).sum()),'retained_negative':int(((s>=threshold)&(y==0)).sum())}
    joblib.dump({'classifier':m,'keep_threshold':threshold,'scope':'procedural proxies only, research candidate'},out,compress=3)
    report.write_text(json.dumps({'scope':'Only original procedural primitive scenes used; no screenshot pixels, labels, or source assets trained or calibrated. Synthetic calibration 3% positive rejection quantile frozen; not a real probability claim.', 'scenes':{'fit':60,'calibration':15,'proxy_test':15},'fit_boxes':len(yt),'threshold':threshold,'calibration':rates(yc,s),'synthetic_challenge':rates(yv,m.predict_proba(xv)[:,1]),'model_sha256':hashlib.sha256(out.read_bytes()).hexdigest()},indent=2)+'\n')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args();main(a.out,a.report)
