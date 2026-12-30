from pathlib import Path
import json,time,hashlib,collections,numpy as np
from sklearn.ensemble import ExtraTreesClassifier
import sklearn
from stress_scene import stress
from rejector import candidate_set,base_batch,reject_features,target_for
from weights import load,encode,FrozenForest
P=Path(__file__).resolve().parent
def dataset(model,cut,start,n,family='train'):
 for i in range(n):
    rgb,hints,fakes=stress(start+i,family);candidates=candidate_set(rgb,hints,fakes)
    fs,base=base_batch(rgb,[x[0] for x in candidates],model,cut)
    rows=[]
    for row,f,pr in zip(candidates,fs,base):
        feat=reject_features(rgb,row[0],f,pr,row[1])
        if feat is None:continue
        good,truthstate,target=target_for(row,pr)
        rows.append((feat,dict(mode=row[1],label=good,truth=truthstate,state=pr['proposed_state'])))
    yield rows
def aggregate(rows,prob,threshold):
 accepted=[r for r,p in zip(rows,prob) if r['state']!='unknown' and p>=threshold]
 hintvis=sum(r['mode']=='hint' and r['truth'] in ('empty','occupied') for r in rows)
 hintunk=sum(r['mode']=='hint' and r['truth']=='unknown' for r in rows)
 broad=[r for r in accepted if r['mode']!='hint']
 broad_good=sum(r['label'] for r in broad)
 bestbroad=sum(r['label'] and r['mode']!='hint' for r in rows)
 return {'accepted':len(accepted),'hint_visible_correct_coverage':sum(r['label'] and r['mode']=='hint' for r in accepted)/max(1,hintvis),
    'hint_unknown_to_empty_rate':sum(r['mode']=='hint' and r['truth']=='unknown' and r['state']=='empty' for r in accepted)/max(1,hintunk),
    'hint_unknown_to_occupied_rate':sum(r['mode']=='hint' and r['truth']=='unknown' and r['state']=='occupied' for r in accepted)/max(1,hintunk),
    'broad_proposal_accept_precision':broad_good/len(broad) if broad else 1.0,'broad_good_retention':broad_good/max(1,bestbroad),'broad_accepted':len(broad)}
def main():
 t=time.time();model,cut=load(P.parent/'items_weights.npz');X=[];Y=[];cnt=collections.Counter()
 # Separate binary rejector predicts whether frozen V1 state and box are both consistent with a visible synthetic slot.
 for i,rows in enumerate(dataset(model,cut,2000000,180)):
  for f,r in rows:
    if r['state']=='unknown':continue # already abstains; preserve this in deployment
    X.append(f);Y.append(r['label']);cnt[(r['mode'],r['label'])]+=1
  if (i+1)%30==0:print('train scenes',i+1,'rows',len(Y),flush=True)
 X=np.asarray(X,dtype=np.float32);Y=np.array(Y)
 params=dict(n_estimators=64,max_depth=13,min_samples_leaf=4,n_jobs=2,random_state=50289)
 clf=ExtraTreesClassifier(class_weight='balanced',**params).fit(X,Y)
 cx=[];cr=[]
 for rows in dataset(model,cut,2100000,55):
    for f,r in rows:cx.append(f);cr.append(r)
 cx=np.asarray(cx,dtype=np.float32);cp=clf.predict_proba(cx)[:,1]
 opts=[]
 for th in (.25,.35,.45,.50,.55,.60,.65,.70,.75,.80,.85,.90,.95,1.01):
    m=aggregate(cr,cp,th);ok=m['hint_unknown_to_empty_rate']<=.02 and m['hint_unknown_to_occupied_rate']<=.05 and m['broad_proposal_accept_precision']>=.80
    opts.append({'threshold':th,'feasible':ok,**m})
 feasible=[o for o in opts if o['feasible']]
 chosen=max(feasible,key=lambda o:((o['hint_visible_correct_coverage']+o['broad_good_retention'])/2,o['threshold']))
 np.savez_compressed(P/'rejector_weights.npz',**encode(clf,'rejector'),cutoff=np.array(chosen['threshold']),feature_version=np.array('v1-frozen-rejector-v2'))
 with np.load(P/'rejector_weights.npz',allow_pickle=False) as w:
    frozen=FrozenForest(w,'rejector');err=float(np.max(np.abs(frozen.predict_proba(X[:64])-clf.predict_proba(X[:64]))));assert err<1e-9
 report={'source_model_sha256':hashlib.sha256((P.parent/'items_weights.npz').read_bytes()).hexdigest(),'source_model_threshold':cut,'training_frames':180,'training_seed_start':2000000,
    'training_candidates':len(Y),'positive':int(Y.sum()),'negative':int((Y==0).sum()),'candidate_mode_counts':{f'{g}:{y}':v for (g,y),v in cnt.items()},
    'input_feature_count':X.shape[1],'calibration_frames':55,'calibration_seed_start':2100000,'calibration_candidates':len(cr),'calibration_policy':'max mean(hint visible correct coverage,broad good retention) subject unknown→empty≤2%, unknown→occupied≤5%, broad candidate accept precision≥80%; synthetic only','calibration_options':opts,'chosen':chosen,'hyperparameters':params,'native_export_error':err,'real_pixels_training':0,'elapsed_s':time.time()-t,'sklearn':sklearn.__version__}
 (P/'training.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
