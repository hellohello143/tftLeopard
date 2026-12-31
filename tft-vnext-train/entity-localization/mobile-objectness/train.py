"""Training and calibration use only original procedural articulated and abstract geometry."""
import json,time,sys,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from verify import Embedder,sha,pool,iou,MODEL_SHA,E,P
# Two separate original geometric generators; no current game images or renders.
sys.path.insert(0,str(E/'native-body-v3/code'));from generate import make
sys.path.insert(0,str(E/'silhouette-proposals'));from audit_dev import fixture
def data(start,n,embedder,profile):
 xs=[];ys=[];scene_counts=[]
 for i in range(n):
    seed=start+i;rng=np.random.default_rng(seed)
    if i%4==0:
        im,r=fixture(seed);gt=[z['xyxy'] for z in r]
    else:
        a,gt=make(seed,profile,size=(640,360));im=Image.fromarray(a)
    q=pool(im);c=[z['bbox_xyxy_px'] for z in q]
    # Add bounded localization jitter for positive examples; choose hard negatives
    # from actual candidate pool and a few random regions, never real game crops.
    for bb in gt:
      for _ in range(3):
        x=int(rng.integers(-3,4));y=int(rng.integers(-3,4));l,t,r,b=bb
        c.append([max(0,l+x),max(0,t+y),min(640,r+x),min(360,b+y)])
    for _ in range(22):
      x=int(rng.integers(90,520));y=int(rng.integers(35,260));w=int(rng.integers(17,35));h=int(rng.integers(22,42))
      c.append([x,y,min(640,x+w),min(360,y+h)])
    pos=[];neg=[]
    for b in c:
      best=max((iou(b,x) for x in gt),default=0)
      if best>=.50:pos.append(b)
      elif best<.15:neg.append(b)
    rng.shuffle(pos);rng.shuffle(neg);pos=pos[:22];neg=neg[:30]
    for y,bb in [(1,b) for b in pos]+[(0,b) for b in neg]:
      xs.append(embedder.embed(im,bb));ys.append(y)
    scene_counts.append([len(pos),len(neg)])
 return np.asarray(xs,np.float32),np.asarray(ys),scene_counts
def go():
 st=time.perf_counter();m=Embedder()
 x,y,a=data(31000,24,m,'train');print('generated train',len(y),flush=True)
 u,v,b=data(42000,8,m,'challenge');print('generated calibration',len(v),flush=True)
 j,k,c=data(53000,8,m,'challenge');print('generated test',len(k),flush=True)
 clf=LogisticRegression(C=4.0,class_weight='balanced',max_iter=500,solver='lbfgs',random_state=42).fit(x,y)
 w=clf.coef_[0].astype(np.float32);bias=np.float32(clf.intercept_[0]);scores=u@w+bias
 threshold=np.float32(np.quantile(scores[v==1],.10));z=j@w+bias;accepted=z>=threshold
 t=int(np.sum(accepted&(k==1)));f=int(np.sum(accepted&(k==0)));miss=int(np.sum(~accepted&(k==1)))
 path=P/'private/generated-verifier.npz';np.savez(path,coef=w,intercept=bias,threshold=threshold)
 result=dict(scope='Synthetic crop class only, all original generated exact scene seeds disjoint; no real screenshot labels, renders, or crops. Frozen local pinned MobileNet pretrained vector only; learned linear margin, not calibrated probability.',backbone_sha256=MODEL_SHA,generated_training_scenes=24,generated_calibration_scenes=8,generated_heldout_scenes=8,training_samples=len(y),calibration_samples=len(v),heldout_samples=len(k),heldout_positive=int((k==1).sum()),heldout_negative=int((k==0).sum()),heldout_true_accepted=t,heldout_wrong_accepted=f,heldout_positive_withheld=miss,heldout_precision=t/max(1,t+f),heldout_recall=t/max(1,t+miss),heldout_f1=2*t/max(1,2*t+f+miss),calibration_target_positive_retention=.90,threshold=float(threshold),private_generated_artifact_sha256=sha(path),training_seconds=round(time.perf_counter()-st,1))
 (P/'public/generated-training-aggregate.json').write_text(json.dumps(result,indent=2)+'\n')
 freeze=dict(scope='Frozen before old real diagnostic scoring; parameters fitted only generated proxy images; no new prospective current screenshot opened.',code_sha256={str(p):sha(P/p) for p in ['train.py','verify.py','../native-body-v3/code/generate.py','../silhouette-proposals/audit_dev.py','../silhouette-proposals/silhouette.py','../silhouette-proposals/combine.py','../thumbnail-ridges-fast/fast_ridges.py']},artifact_sha=sha(path),backbone_sha=MODEL_SHA)
 (P/'private/freeze.json').write_text(json.dumps(freeze,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':go()
