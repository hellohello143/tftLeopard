"""Train only on generated geometric proxies, never ingest a source file or real annotations."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,hashlib,json,time
from pathlib import Path
import joblib,numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from scipy.optimize import linear_sum_assignment
from model import get_features,ious,nms,predict_array
from generate import make
P=Path(__file__).resolve().parent;OUT=P.parent/'private'
def matches(pred,gt):
 a=ious(np.asarray(pred,dtype=np.int32).reshape(-1,4),np.asarray(gt,dtype=np.int32).reshape(-1,4))
 if not len(pred) or not len(gt): return 0
 i,j=linear_sum_assignment((a>=.5)*(100+a),maximize=True)
 return int((a[i,j]>=.5).sum())
def evaluate(rows,classifier,threshold,cap):
 total=[0,0,0]
 for f,b,g in rows:
  s=classifier.predict_proba(f)[:,1];ids=np.flatnonzero(s>=threshold)
  ids=ids[np.argsort(-s[ids],kind='stable')[:1000]]
  sel=ids[nms(b[ids],s[ids],.47,cap)] if len(ids) else []
  h=matches(b[sel] if len(sel) else [],g);total[0]+=h;total[1]+=len(sel)-h;total[2]+=len(g)-h
 tp,fp,fn=total;precision=tp/max(1,tp+fp);recall=tp/max(1,tp+fn);return dict(tp=tp,fp=fp,fn=fn,precision=precision,recall=recall,f1=2*precision*recall/max(1e-12,precision+recall))
def main():
 rng=np.random.default_rng(61);xx=[];yy=[];t=time.perf_counter()
 for i in range(84):
  # Train multiple actual and half-size aspect-preserving viewport geometries, without source images.
  size=[(1280,720),(640,360),(960,540)][i%3];rgb,gt=make(10000+i,'train',size);f,b=get_features(rgb);a=ious(b,np.asarray(gt))
  best=a.max(1) if len(gt) else np.zeros(len(b))
  pos=np.flatnonzero(best>=.5);hard=np.flatnonzero((best>=.18)&(best<.4));neg=np.flatnonzero(best<.18)
  ids=np.concatenate([pos,rng.choice(hard,min(len(hard),110),replace=False),rng.choice(neg,min(len(neg),180),replace=False)])
  xx.append(f[ids]);yy.append((best[ids]>=.5).astype(np.int8))
  if (i+1)%14==0:print('generated train',i+1,'samples',sum(map(len,yy)),'sec',round(time.perf_counter()-t,1),flush=True)
 X=np.concatenate(xx);y=np.concatenate(yy);print('training',X.shape,'positive',int(y.sum()),flush=True)
 clf=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,learning_rate=.10,l2_regularization=1.0,min_samples_leaf=20,random_state=72).fit(X,y)
 def split(start,n,profile):
  out=[]
  for i in range(n):
   size=[(1280,720),(640,360),(960,540)][i%3];rgb,g=make(start+i,profile,size);f,b=get_features(rgb);out.append((f,b,g))
  return out
 cal=split(20000,12,'train');table=[]
 # Calibration thresholds chosen by F1, tie stricter; candidate cap fixed 80.
 for thr in (.35,.45,.55,.65,.75,.85,.90):
  row=evaluate(cal,clf,thr,80)|{'threshold':thr};table.append(row);print('cal',row,flush=True)
 chosen=max(table,key=lambda x:(x['f1'],x['threshold']));artifact={'classifier':clf,'threshold':chosen['threshold'],'nms':.47,'cap':80,'scope':'original geometric proxy training only, candidate-only'}
 weights=OUT/'body-objectness.joblib';joblib.dump(artifact,weights,compress=3)
 held=split(30000,15,'challenge');test=evaluate(held,clf,chosen['threshold'],80)
 report={'scope':'synthetic training/calibration/test only, distinct seed ranges, no real source training','train_frames':84,'train_samples':len(y),'train_positives':int(y.sum()),'cal_frames':12,'heldout_hard_frames':15,'calibration':table,'chosen_threshold':chosen['threshold'],'synthetic_test':test,'weights_sha256':hashlib.sha256(weights.read_bytes()).hexdigest(),'runtime_seconds':time.perf_counter()-t}
 (OUT/'synthetic-training.json').write_text(json.dumps(report,indent=2)+'\n');print('TEST',report['synthetic_test'],flush=True)
if __name__=='__main__':main()
