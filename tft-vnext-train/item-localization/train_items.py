from pathlib import Path
import json,time,numpy as np
from sklearn.ensemble import ExtraTreesClassifier,ExtraTreesRegressor
import sklearn
from item_synthetic import draw_scene
from item_localize import features,STATES,predict_one,iou,FEATURE_VERSION
from weights import encode,load
P=Path(__file__).resolve().parent
def macro(y,p):
 f=[]
 for s in STATES:
  tp=sum(a==s and b==s for a,b in zip(y,p));fp=sum(a!=s and b==s for a,b in zip(y,p));fn=sum(a==s and b!=s for a,b in zip(y,p));f.append(2*tp/max(1,2*tp+fp+fn))
 return sum(f)/len(f)
def main():
 start=time.time();X=[];Y=[];XR=[];YR=[];n=360
 for i in range(n):
  img,hints=draw_scene(1000000+i)
  for h in hints:
   f=features(img,h)
   if f is None:continue
   X.append(f);Y.append(STATES.index(h['truth_state']))
   if h['truth_state']!='unknown':
    x0,y0,x1,y1=h['hint_xyxy'];w=x1-x0;hh=y1-y0;b=h['truth_xyxy']
    XR.append(f);YR.append([(b[0]-x0)/w,(b[1]-y0)/hh,(b[2]-x0)/w,(b[3]-y0)/hh])
  if (i+1)%100==0:print('train',i+1,len(Y),flush=True)
 params=dict(n_estimators=64,max_depth=14,min_samples_leaf=3,n_jobs=2,random_state=32831)
 X=np.asarray(X,dtype=np.float32); XR=np.asarray(XR,dtype=np.float32);Y=np.asarray(Y);YR=np.asarray(YR)
 clf=ExtraTreesClassifier(class_weight='balanced',**params).fit(X,Y);reg=ExtraTreesRegressor(**params).fit(XR,YR)
 model={'classifier':clf,'regressor':reg}
 # Independent seeded calibration. Optimize macro F1 with unknown as explicit class.
 scores=[];truth=[]
 for i in range(80):
  img,hs=draw_scene(1100000+i,'challenge' if i%3==0 else 'train')
  for h in hs:
   f=features(img,h)
   if f is not None:scores.append(clf.predict_proba(f[None,:])[0]);truth.append(h['truth_state'])
 cuts=[.34,.40,.45,.50,.55,.60,.65,.70,.80,.90];cal=[]
 for cut in cuts:
  pred=[STATES[int(np.argmax(p))] if max(p)>=cut else 'unknown' for p in scores]
  cal.append({'threshold':cut,'macro_f1':macro(truth,pred)})
 cutoff=max(cal,key=lambda x:(x['macro_f1'],x['threshold']))['threshold']
 np.savez_compressed(P/'items_weights.npz',**encode(clf,'classifier'),**encode(reg,'regressor'),cutoff=np.array(cutoff),feature_version=np.array(FEATURE_VERSION),classes=np.array(STATES))
 frozen,_,=load(P/'items_weights.npz')
 errs={'classifier':float(np.max(np.abs(clf.predict_proba(X[:64])-frozen['classifier'].predict_proba(X[:64])))),'regressor':float(np.max(np.abs(reg.predict(XR[:64])-frozen['regressor'].predict(XR[:64]))))}
 assert max(errs.values())<1e-9
 result={'training_frames':n,'train_seed_start':1000000,'training_slot_examples':len(Y),'training_class_counts':{s:int((Y==i).sum()) for i,s in enumerate(STATES)},'regression_training_visible_slots':len(YR),'calibration_frames':80,'calibration_seed_start':1100000,'calibration_examples':len(truth),'calibration':cal,'threshold':cutoff,'features':X.shape[1],'classes':STATES,'hyperparameters':params,'real_source_pixels_used_for_training':0,'export_max_abs_errors':errs,'elapsed_s':time.time()-start,'sklearn_version':sklearn.__version__}
 (P/'training.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
