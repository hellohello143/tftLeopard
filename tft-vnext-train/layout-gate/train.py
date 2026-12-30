"""Train/freeze weights from synthetic generator; evaluate without any real image input."""
import argparse,json,hashlib, time, platform
from pathlib import Path
from collections import Counter
import joblib, numpy as np, sklearn, PIL
from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor
from render import SPLITS,FIELDS,generate
from model import features,FEATURE_VERSION
P=Path(__file__).resolve().parent
def write(name,obj):
 (P/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")
def truth(meta,field):return meta['states'][field] in (('visible',) if field!='shop' else ('empty','partial','occupied'))
def iou(a,b):
 x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]))
 union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-x*y
 return x*y/union if union>0 else 0.
def summarize(model, X, metas, returnrows=False):
 rows=[]; summary={}
 for fld in FIELDS:
  c=model['classifiers'][fld];p=c.predict_proba(X); pred=c.classes_[p.argmax(1)]
  true=np.array([r['states'][fld] for r in metas]); vt=np.array([truth(r,fld) for r in metas])
  vcs=['visible'] if fld!='shop' else ['empty','partial','occupied']
  pv=p[:,np.isin(c.classes_,vcs)].sum(1)
  vis_top=np.isin(pred,vcs); accept=vis_top & (pv>=model['thresholds'][fld]['visibility'])
  occ_accept=accept & (p.max(1)>=model['thresholds'][fld]['occupancy']) if fld=='shop' else np.zeros(len(metas),bool)
  b=np.clip(model['localizers'][fld].predict(X),0,1)
  vious=np.array([iou(a,r['boxes_xyxy'][fld]) if v else 0 for a,r,v in zip(b,metas,vt)])
  def results(ix):
   return {"n":int(ix.sum()),"true_visible":int((ix&vt).sum()),"raw_exact_state":int((ix&(true==pred)).sum()),"raw_visible_binary_correct":int((ix&(vt==vis_top)).sum()),"accepted_visible":int((ix&accept).sum()),"correct_accepted_visible":int((ix&accept&vt).sum()),"incorrectly_accepted_hidden":int((ix&accept&~vt).sum()),"hidden_withheld":int((ix&~accept&~vt).sum()),"visible_withheld":int((ix&~accept&vt).sum()),"accepted_visible_iou_ge_0_5":int((ix&accept&vt&(vious>=.5)).sum()),"mean_iou_true_visible_all_proposals":round(float(vious[ix&vt].mean()),5) if (ix&vt).any() else None,"mean_iou_accepted_visible":round(float(vious[ix&vt&accept].mean()),5) if (ix&vt&accept).any() else None,"occupancy_candidate_emitted":int((ix&occ_accept).sum()),"occupancy_candidate_correct":int((ix&occ_accept&(true==pred)).sum()),"empty_candidates_on_unknown_visibility":int((ix&occ_accept&~vt&(pred=='empty')).sum())}
  summary[fld]={"all":results(np.ones(len(metas),bool)),"by_layout":{lay:results(np.array([r['layout']==lay for r in metas])) for lay in sorted(set(r['layout'] for r in metas))},"by_quality":{q:results(np.array([r['quality']==q for r in metas])) for q in sorted(set(r['quality'] for r in metas))},"state_confusion":{s:{t:int(((true==s)&(pred==t)).sum()) for t in c.classes_} for s in c.classes_}}
  if returnrows:
   for i,r in enumerate(metas):
    rows.append({"sample_id":r['sample_id'],"field":fld,"truth":str(true[i]),"true_xyxy":r['boxes_xyxy'][fld],"raw_top":str(pred[i]),"p_visible":round(float(pv[i]),5),"visibility_candidate":bool(accept[i]),"occupancy_candidate":str(pred[i]) if occ_accept[i] else None,"proposal_xyxy":b[i].tolist() if accept[i] else None,"proposal_iou":round(float(vious[i]),5) if vt[i] else None})
 return summary,rows
def calibrate_one(c,X,meta,fld):
 p=c.predict_proba(X);pred=c.classes_[p.argmax(1)];true=np.array([r['states'][fld] for r in meta]);vt=np.array([truth(r,fld) for r in meta]);vcs=['visible'] if fld!='shop' else ['empty','partial','occupied'];pv=p[:,np.isin(c.classes_,vcs)].sum(1)
 vis_top=np.isin(pred,vcs)
 # Threshold policy predeclared: 1% FPR max on truly hidden/obscured synthetic val, >=20 accepted.
 # If unreachable, withhold all; no real-image calibration and no synthetic test threshold tuning.
 choices=[i/100 for i in range(50,100)]
 eligible=[]
 for t in choices:
  accept=vis_top&(pv>=t); f=int((accept&~vt).sum())
  if accept.sum()>=20 and f/max(1,int((~vt).sum()))<=.01:eligible.append((int((accept&vt).sum()),-t,t,f,int(accept.sum())))
 if eligible:
  _,_,v,fp,n=max(eligible)
 else:v,fp,n=1.01,0,0
 occ=1.01
 if fld=='shop':
  for t in choices:
   mask=(p.max(1)>=t)&vis_top&(pv>=v)
   if mask.sum()>=20 and float((true[mask]==pred[mask]).mean())>=.98:occ=t;break
 return {"visibility":v,"occupancy":occ,"calibration_accepts":n,"calibration_hidden_false_accepts":fp,"calibration_hidden_total":int((~vt).sum())}
def main():
 start=time.monotonic(); X={}; M={}
 with (P/'samples.jsonl').open('w') as out:
  for s,(_,count,_,_) in SPLITS.items():
   m=[]; x=[]
   for i in range(count):
    image,row=generate(s,i)
    row['raw_rgb_sha256']=hashlib.sha256(image.tobytes()).hexdigest()
    out.write(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n')
    m.append(row);x.append(features(image))
   X[s]=np.vstack(x);M[s]=m
   if s=='train':print('features',s,X[s].shape,flush=True)
   else:print('features',s,X[s].shape,flush=True)
 model={"feature_version":FEATURE_VERSION,"dataset_class":"synthetic","classifiers":{},"localizers":{},"thresholds":{}}
 for i,fld in enumerate(FIELDS):
  c=ExtraTreesClassifier(n_estimators=96,max_depth=19,min_samples_leaf=2,max_features='sqrt',class_weight='balanced',random_state=100+i,n_jobs=1)
  c.fit(X['train'],[r['states'][fld] for r in M['train']])
  mask=np.array([truth(r,fld) for r in M['train']])
  reg=ExtraTreesRegressor(n_estimators=80,max_depth=15,min_samples_leaf=3,max_features=.22,random_state=200+i,n_jobs=1)
  reg.fit(X['train'][mask],np.array([r['boxes_xyxy'][fld] for r in M['train'] if truth(r,fld)]))
  model['classifiers'][fld]=c;model['localizers'][fld]=reg;model['thresholds'][fld]=calibrate_one(c,X['val'],M['val'],fld)
  print('trained',fld,model['thresholds'][fld],flush=True)
 # Freeze once calibrated, before seeing synthetic test or any historical results.
 weight=P/'layout-gate.joblib';joblib.dump(model,weight,compress=3)
 wh=hashlib.sha256(weight.read_bytes()).hexdigest()
 val,_=summarize(model,X['val'],M['val'])
 test,rows=summarize(model,X['test'],M['test'],True)
 write('synthetic-results.json',{"status":"synthetic only","weight_sha256":wh,"thresholds":model['thresholds'],"val":val,"test":test})
 with (P/'synthetic-frame-results.jsonl').open('w') as f:
  for r in rows:f.write(json.dumps(r,separators=(',',':'))+'\n')
 manifest={"version":"1.0","status":"generated-synthetic-training","generator_sha256":hashlib.sha256((P/'render.py').read_bytes()).hexdigest(),"feature_sha256":hashlib.sha256((P/'model.py').read_bytes()).hexdigest(),"seed_ranges":{k:[v[0],v[0]+v[1]-1] for k,v in SPLITS.items()},"family_ranges":{k:[v[2],v[3]-1] for k,v in SPLITS.items()},"counts":{s:len(m) for s,m in M.items()},"pixel_files_packaged":0,"historical_training_frames":0,"real_games":0,"weights_sha256":wh,"samples_sha256":hashlib.sha256((P/'samples.jsonl').read_bytes()).hexdigest(),"versions":{"python":platform.python_version(),"numpy":np.__version__,"pillow":PIL.__version__,"sklearn":sklearn.__version__,"joblib":joblib.__version__},"elapsed_seconds_approx":round(time.monotonic()-start,2),"class_counts":{s:{f:dict(Counter(r['states'][f] for r in m)) for f in FIELDS} for s,m in M.items()}}
 write('manifest.json',manifest)
 print('done',wh,'duration',manifest['elapsed_seconds_approx'],flush=True)
 for f,s in test.items():print(f,s['all'],flush=True)
if __name__=='__main__':main()
