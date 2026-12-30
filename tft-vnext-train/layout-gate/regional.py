"""Second arm: frozen first-stage ROIs + fresh procedural regional classifier.
No historical pixels or labels for training/calibration. Fresh synthetic train/cal/test.
"""
import hashlib,json,platform,time
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
import joblib,sklearn,PIL
from sklearn.ensemble import ExtraTreesClassifier
from render import SPLITS, FIELDS, generate
from model import features, candidate
from train import calibrate_one, iou, truth
P=Path(__file__).resolve().parent
NEW={"regional_train":(400000,1600,44,68),"regional_val":(500000,400,68,76),"regional_test":(600000,500,76,88)}
REGIONAL_FEATURE_VERSION="regional-attention-2"
def fit_features(image,b,base_scores):
 w,h=image.size;cx=(b[0]+b[2])/2;cy=(b[1]+b[3])/2;ww=max(.015,b[2]-b[0]);hh=max(.012,b[3]-b[1])
 out=[np.asarray(b),np.asarray(base_scores)]
 # Local and extended neighborhood: grayscale, saturation, gradients, contrast statistics.
 for sx,sy in ((1,1),(2.3,2.8),(4.,2.)):
  r=(max(0,round((cx-ww*sx/2)*w)),max(0,round((cy-hh*sy/2)*h)),min(w,round((cx+ww*sx/2)*w)),min(h,round((cy+hh*sy/2)*h)))
  crop=np.asarray(image.crop(r).resize((64,32),Image.Resampling.BILINEAR),dtype=np.float32)/255
  lum=crop@np.array([.299,.587,.114],np.float32);sat=crop.max(-1)-crop.min(-1)
  dx=np.abs(np.diff(lum,axis=1,prepend=lum[:,:1]));dy=np.abs(np.diff(lum,axis=0,prepend=lum[:1,:]))
  for a in (lum,sat,dx,dy):
   pool=a.reshape(8,4,16,4)
   out.append(pool.mean((1,3)).ravel());out.append(pool.max((1,3)).reshape(8,16).mean(0))
   out.append(np.asarray([a.mean(),a.std(),np.quantile(a,.10),np.quantile(a,.90)]))
  local=(lum-lum.mean())/max(.025,lum.std());out.append(local.reshape(8,4,16,4).mean((1,3)).ravel())
 return np.concatenate(out).astype(np.float32)
def get_boxes_scores(base,field,ft):
 bs=np.clip(base['localizers'][field].predict(ft),0,1)
 scores=base['classifiers'][field].predict_proba(ft)
 return bs,scores
def regional_candidate(base,model,image):
 ft=features(image)[None,:];out={}
 for f in FIELDS:
  b,p0=get_boxes_scores(base,f,ft);c=model['classifiers'][f]
  p=c.predict_proba(fit_features(image,b[0],p0[0])[None,:])[0]
  pp={str(k):float(v) for k,v in zip(c.classes_,p)}
  vis={'visible'} if f!='shop' else {'empty','partial','occupied'}; pv=sum(pp.get(k,0) for k in vis);best=max(pp,key=pp.get);cfg=model['thresholds'][f]
  accept=best in vis and pv>=cfg['visibility'];occ=f=='shop' and accept and pp[best]>=cfg['occupancy']
  out[f]={"visibility_candidate":'candidate_visible' if accept else 'withheld',"p_visible":round(pv,6),"raw_state_top":best,"raw_state_scores":{k:round(v,6) for k,v in pp.items()},"proposal_xyxy":b[0].tolist() if accept else None,"diagnostic_proposal_xyxy":b[0].tolist(),"occupancy_candidate":best if occ else None,"accepted_game_state":None}
 return out
def collect(base):
 SPLITS.update(NEW);datasets={};P2=P/'regional';P2.mkdir(exist_ok=True)
 with (P2/'samples.jsonl').open('w') as out:
  for s,(_,n,_,_) in NEW.items():
   m=[];x={f:[] for f in FIELDS};bb={f:[] for f in FIELDS};p0={f:[] for f in FIELDS}
   # Small batches avoid retaining all full native RGB frames in memory
   for off in range(0,n,24):
    imgs=[];ft=[]
    for i in range(off,min(n,off+24)):
     im,r=generate(s,i);r['raw_rgb_sha256']=hashlib.sha256(im.tobytes()).hexdigest();m.append(r);imgs.append(im);ft.append(features(im));out.write(json.dumps(r,separators=(',',':'))+'\n')
    ft=np.vstack(ft)
    for f in FIELDS:
     b,pr=get_boxes_scores(base,f,ft)
     x[f].extend(fit_features(im,box,p) for im,box,p in zip(imgs,b,pr))
     bb[f].extend(b);p0[f].extend(pr)
   datasets[s]=dict(X={f:np.vstack(a) for f,a in x.items()},M=m,B={f:np.vstack(a) for f,a in bb.items()},p0={f:np.vstack(a) for f,a in p0.items()})
   print('regional',s,n,flush=True)
 return datasets
def compare(model,base,D):
 summary={};rows=[]
 for s in ('regional_val','regional_test'):
  dd=D[s]; m=dd['M'];summary[s]={}
  for f in FIELDS:
   true=np.asarray([r['states'][f] for r in m]);vt=np.asarray([truth(r,f) for r in m]);vcs=['visible'] if f!='shop' else ['empty','partial','occupied']
   c=model['classifiers'][f]
   sets=[('global_original',base['classifiers'][f],dd['p0'][f],base['thresholds'][f]),('regional',c,c.predict_proba(dd['X'][f]),model['thresholds'][f])]
   summary[s][f]={}
   for tag,clf,p,cfg in sets:
    pred=clf.classes_[p.argmax(1)]; pv=p[:,np.isin(clf.classes_,vcs)].sum(1);accept=np.isin(pred,vcs)&(pv>=cfg['visibility']);occ=(accept&(p.max(1)>=cfg['occupancy'])) if f=='shop' else np.zeros(len(m),bool)
    viou=np.asarray([iou(b,r['boxes_xyxy'][f]) if v else 0 for b,r,v in zip(dd['B'][f],m,vt)])
    def metric(mask):
     return dict(n=int(mask.sum()),true_visible=int((mask&vt).sum()),accepted_visible=int((mask&accept).sum()),correctly_accepted_visible=int((mask&accept&vt).sum()),hidden_false_accept=int((mask&accept&~vt).sum()),hidden_truth=int((mask&~vt).sum()),visible_withheld=int((mask&~accept&vt).sum()),raw_visibility_correct=int((mask&(np.isin(pred,vcs)==vt)).sum()),iou_accepted_ge_05=int((mask&accept&vt&(viou>=.5)).sum()),occupancy_candidates=int((mask&occ).sum()),occupancy_correct=int((mask&occ&(pred==true)).sum()))
    summary[s][f][tag]={"all":metric(np.ones(len(m),bool)),"by_layout":{k:metric(np.asarray([r['layout']==k for r in m])) for k in sorted({r['layout'] for r in m})},"by_quality":{k:metric(np.asarray([r['quality']==k for r in m])) for k in sorted({r['quality'] for r in m})}}
    if s=='regional_test':
     for i,r in enumerate(m):rows.append(dict(sample_id=r['sample_id'],model=tag,field=f,truth=str(true[i]),p_visible=round(float(pv[i]),6),raw_top=str(pred[i]),accepted_visibility_candidate=bool(accept[i]),occupancy_candidate=str(pred[i]) if occ[i] else None,diagnostic_box=dd['B'][f][i].tolist(),iou_if_visible=round(float(viou[i]),6) if vt[i] else None))
 return summary,rows
def main():
 start=time.monotonic();P2=P/'regional';mh=json.loads((P/'manifest.json').read_text());bh=hashlib.sha256((P/'layout-gate.joblib').read_bytes()).hexdigest()
 assert bh==mh['weights_sha256']
 base=joblib.load(P/'layout-gate.joblib');D=collect(base);C={"feature_version":REGIONAL_FEATURE_VERSION,"base_weight_sha256":bh,"classifiers":{},"thresholds":{}}
 for i,f in enumerate(FIELDS):
  c=ExtraTreesClassifier(n_estimators=128,max_depth=17,min_samples_leaf=2,max_features='sqrt',class_weight='balanced',random_state=440+i,n_jobs=1)
  td=D['regional_train'];vd=D['regional_val'];c.fit(td['X'][f],[r['states'][f] for r in td['M']]);cfg=calibrate_one(c,vd['X'][f],vd['M'],f)
  C['classifiers'][f]=c;C['thresholds'][f]=cfg;print(f,cfg,flush=True)
 weight=P2/'regional-gate.joblib';joblib.dump(C,weight,compress=3);wh=hashlib.sha256(weight.read_bytes()).hexdigest()
 summary,rows=compare(C,base,D)
 (P2/'results.json').write_text(json.dumps(dict(status='fresh original synthetic-only benchmark, no real-data calibration',weight_sha256=wh,base_weight_sha256=bh,summary=summary,thresholds=C['thresholds']),indent=2)+"\n")
 with (P2/'frame-results.jsonl').open('w') as out:
  for r in rows:out.write(json.dumps(r,separators=(',',':'))+'\n')
 man=dict(dataset_class='synthetic',real_training_games=0,real_training_frames=0,base_weight_sha256=bh,regional_weight_sha256=wh,seed_ranges={k:[v[0],v[0]+v[1]-1] for k,v in NEW.items()},style_ranges={k:[v[2],v[3]-1] for k,v in NEW.items()},counts={k:v[1] for k,v in NEW.items()},sample_sha256=hashlib.sha256((P2/'samples.jsonl').read_bytes()).hexdigest(),elapsed_seconds=round(time.monotonic()-start,2),class_counts={s:{f:dict(Counter(r['states'][f] for r in d['M'])) for f in FIELDS} for s,d in D.items()},versions=mh['versions'])
 (P2/'manifest.json').write_text(json.dumps(man,indent=2)+"\n")
 for f,r in summary['regional_test'].items():print(f,{k:v['all'] for k,v in r.items()},flush=True)
if __name__=='__main__':main()
