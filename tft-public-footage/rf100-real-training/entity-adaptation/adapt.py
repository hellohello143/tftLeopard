"""Experimental private RF100 body-localizer adaptation.
Fitting/calibration obeys predeclared date partition. Test is read only after weights freeze.
External Yolo boxes are reference labels (not complete scene/true background ground truth).
"""
from pathlib import Path
import argparse,collections,hashlib,json,sys,time
import numpy as np
from PIL import Image
from sklearn.ensemble import ExtraTreesClassifier,ExtraTreesRegressor
import sklearn
P=Path(__file__).resolve().parent;D=P.parent;ROOT=D.parents[1]
V2=ROOT/'tft-vnext-train/entity-localization/v2';sys.path.insert(0,str(V2))
from localize import get_candidates, baseline_box,body_from_offsets,iou,match,FEATURE_VERSION,FEATURE_NAMES
from weights import encode,load
SPLITS=('train','calibration','test')
CUTS=(.10,.20,.30,.40,.50,.60,.70,.80,.90)
PARAMS=dict(n_estimators=80,max_depth=11,min_samples_leaf=3,max_features='sqrt',n_jobs=1,random_state=20261230)
REG_PARAMS=dict(n_estimators=80,max_depth=11,min_samples_leaf=3,max_features=.40,n_jobs=1,random_state=20261231)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def metrics(c):
 t,p,n=map(int,c);pr=t/(t+p) if t+p else None;re=t/(t+n) if t+n else None;f=2*t/(2*t+p+n) if 2*t+p+n else None
 return dict(tp=t,unmatched_prediction_boxes=p,unmatched_reference_boxes=n,precision_label_relative=pr,recall_label_relative=re,f1_label_relative=f)
def box_from_row(r,w,h):
 cx,cy,ww,hh=[r[k] for k in ('cx','cy','width','height')]
 return [max(0,(cx-ww/2)*w),max(0,(cy-hh/2)*h),min(w,(cx+ww/2)*w),min(h,(cy+hh/2)*h)]
def manifest(s):
 r=[r for r in json.loads((D/'manifest.json').read_text()) if r['split']==s]
 assert all(x['source_split']=='train' and x['verified'] and x['source_license']=='CC-BY-4.0' for x in r)
 b=collections.defaultdict(list)
 for l in (D/'entity-boxes.jsonl').read_text().splitlines():
  z=json.loads(l)
  if z['split']==s:
   b[z['local_name']].append(z)
 return r,b
def features_for(s):
 rows,boxes=manifest(s)
 for r in rows:
  path=D/'private'/r['local_name']
  if sha(path)!=r['image_sha256_from_lfs']:raise ValueError('historical source hash mismatch')
  rgb=np.asarray(Image.open(path).convert('RGB'));h,w=rgb.shape[:2]
  gt=[box_from_row(x,w,h) for x in boxes[r['local_name']]]
  if any(x[0]>=x[2] or x[1]>=x[3] for x in gt):raise ValueError('invalid reference geometry')
  fs,markers=get_candidates(rgb)
  yield dict(row=r,X=fs,markers=markers,gt=gt,w=w,h=h)
def anchor_close(m,g):
 cx=(m[0]+m[2])/2;cy=(m[1]+m[3])/2;gx=(g[0]+g[2])/2;gw=max(1,g[2]-g[0]);gh=max(1,g[3]-g[1])
 return abs(cx-gx)<=.35*gw and abs(cy-g[1])<=.30*gh
def assignments(item):
 for v,m in zip(item['X'],item['markers']):
  p=baseline_box(m,item['w'],item['h']);scores=sorted([(iou(p,g),i) for i,g in enumerate(item['gt'])],reverse=True)
  if not scores:
   yield 'ambiguous',v,m,None;continue
  score,i=scores[0];g=item['gt'][i];second=scores[1][0] if len(scores)>1 else 0.
  # Use body overlap and anchor-near-reference-top; discard ambiguous overlaps.
  # Negative = distant from every available annotation, NOT independently verified no entity.
  positive=(score>=.25 or (score>=.10 and anchor_close(m,g))) and score-second>=.08
  negative=score<=.05 and not any(anchor_close(m,x) for x in item['gt'])
  if positive:yield 'positive',v,m,g
  elif negative:yield 'proxy_negative',v,m,None
  else:yield 'ambiguous',v,m,None
def candidates(item,clf,reg,cut,geometry):
 f,m=item['X'],item['markers'];w,h=item['w'],item['h']
 if len(m)==0:return []
 scores=clf.predict_proba(f)[:,1] if clf is not None else ((f[:,2]>=2.8)&(f[:,3]>=.58)&(f[:,0]>=12)&(f[:,1]>=2)&(f[:,1]<=10)).astype(float)
 offs=reg.predict(f) if reg is not None else None
 out=[]
 for i in sorted(range(len(m)),key=lambda i:(-scores[i],i)):
  if scores[i]<cut:continue
  bar=m[i];body=baseline_box(bar,w,h) if geometry=='heuristic' else body_from_offsets(bar,offs[i],w,h)
  if body[0]>=body[2] or body[1]>=body[3]:continue
  if any(iou(bar,r['marker_xyxy'])>.45 for r in out):continue
  out.append(dict(marker_xyxy=bar,estimated_body_xyxy=body,score=float(scores[i])))
 return out
def tally(items,clf,reg,cut,geometry,threshold=.5,returnrows=False,tag=None):
 sums=np.zeros(3,dtype=int);r=[]
 for x in items:
  p=candidates(x,clf,reg,cut,geometry);q=match([a['estimated_body_xyxy'] for a in p],x['gt'],threshold);sums+=q
  if returnrows:r.append({'local_name':x['row']['local_name'],'source_sha256':x['row']['image_sha256_from_lfs'],'mode':tag,'n_reference':len(x['gt']),'candidates':p,'iou_threshold':threshold,'match_counts':metrics(q)})
 return metrics(sums),r
def train():
 start=time.monotonic()
 # Only train rows read as image inputs in the following fit loop.
 train=list(features_for('train'));X=[];Y=[];XR=[];YR=[];counts=collections.Counter();byframe=[]
 for item in train:
  local=collections.Counter()
  for key,v,m,g in assignments(item):
   counts[key]+=1;local[key]+=1
   if key=='ambiguous':continue
   X.append(v);Y.append(int(key=='positive'))
   if key=='positive':
    cx=(m[0]+m[2])/2;cy=(m[1]+m[3])/2;ww=max(1,m[2]-m[0])
    XR.append(v);YR.append([(g[0]-cx)/ww,(g[1]-cy)/ww,(g[2]-cx)/ww,(g[3]-cy)/ww])
  byframe.append(dict(local_name=item['row']['local_name'],**dict(local)))
 X=np.asarray(X,np.float32);Y=np.asarray(Y);XR=np.asarray(XR,np.float32);YR=np.asarray(YR,np.float32)
 assert sum(Y)>=30 and sum(Y==0)>=30
 c=ExtraTreesClassifier(class_weight='balanced',**PARAMS).fit(X,Y);reg=ExtraTreesRegressor(**REG_PARAMS).fit(XR,YR)
 # Calibration only. The fixed threshold ladder and objective are declared above; never use test labels.
 cal=list(features_for('calibration'));sweep={}
 for geometry in ('heuristic','adapted'):
  vals={str(t):tally(cal,c,reg,t,geometry)[0] for t in CUTS}
  cutoff=max(CUTS,key=lambda t:(vals[str(t)]['f1_label_relative'] or 0,t))
  sweep[geometry]=dict(threshold=cutoff,table=vals)
 # Save distinct numeric arrays; private release only because actual game frames used.
 out=P/'private'/'real-adapted-weights.npz';P.joinpath('private').mkdir(exist_ok=True)
 np.savez_compressed(out,**encode(c,'classifier'),**encode(reg,'regressor'),cutoff=np.array(sweep['adapted']['threshold']),feature_version=np.array(FEATURE_VERSION))
 frozen,cut=load(out)
 cerr=float(np.max(np.abs(frozen['classifier'].predict_proba(X[:64])-c.predict_proba(X[:64]))));rerr=float(np.max(np.abs(frozen['regressor'].predict(XR[:64])-reg.predict(XR[:64]))))
 assert cerr<1e-9 and rerr<1e-9
 report={'scope':'private actual historical still-image research, no public real-trained weights or source pixels','status':'frozen before heldout frames decoded','weight_sha256':sha(out),'feature_version':FEATURE_VERSION,'train_images':len(train),'train_reference_boxes':sum(len(x['gt']) for x in train),'training_assignments':dict(counts),'per_train_frame_assignments':byframe,'classifier_params':PARAMS,'regressor_params':REG_PARAMS,'fit_scope':'train date groups only','calibration_scope':'calibration date group only','threshold_selection':'max label-relative body F1 at IoU .5; equal F1 -> higher cutoff, no test use','calibration':sweep,'versions':{'sklearn':sklearn.__version__,'numpy':np.__version__},'portable_parity_error':{'classifier':cerr,'regressor':rerr},'elapsed_seconds':round(time.monotonic()-start,3),'labels_sha256':sha(D/'entity-boxes.jsonl')}
 (P/'training.json').write_text(json.dumps(report,indent=2)+'\n');print('frozen',report['weight_sha256'],report['training_assignments'],{k:v['threshold'] for k,v in sweep.items()},flush=True)
 return report
def evaluate():
 meta=json.loads((P/'training.json').read_text());weights=P/'private'/'real-adapted-weights.npz'
 if sha(weights)!=meta['weight_sha256']:raise ValueError('adapted model not frozen')
 if sha(D/'entity-boxes.jsonl')!=meta['labels_sha256']:raise ValueError('reference labels changed')
 base,bc=load(V2/'weights.npz');real,rc=load(weights);hc=meta['calibration']['heuristic']['threshold']
 modes={'heuristic_fixed':(None,None,1.,'heuristic'),'frozen_v2_full':(base['classifier'],base['regressor'],bc,'adapted'),'frozen_v2_hybrid':(base['classifier'],None,bc,'heuristic'),'real_adapted_gate_heuristic':(real['classifier'],None,hc,'heuristic'),'real_adapted_gate_and_body':(real['classifier'],real['regressor'],rc,'adapted')}
 results={};rows=[]
 # Test images and annotations not passed to fit. Report also train & calibration diagnostics separately.
 for s in SPLITS:
  items=list(features_for(s));rs={}
  for tag,(c,r,t,g) in modes.items():
   vals={}
   for iou_min in (.25,.50,.75):
    v,x=tally(items,c,r,t,g,iou_min,returnrows=(iou_min==.5),tag=tag);vals[str(iou_min)]=v
    if iou_min==.5:rows.extend(dict(z,split=s) for z in x)
   rs[tag]={'cutoff':t,'metrics':vals}
  results[s]={'images':len(items),'reference_boxes':sum(len(x['gt']) for x in items),'proposal_count':sum(len(x['markers']) for x in items),'modes':rs}
 (P/'results.json').write_text(json.dumps({'scope':'external reference box-relative evaluation, not complete real entities','frozen_adapted_sha256':meta['weight_sha256'],'frozen_base_sha256':sha(V2/'weights.npz'),'results':results,'limitation':'Unmatched prediction boxes may depict unannotated entities; no true-negative ground truth. Historical screenshot date groups only, match independence and exact current patch not established.'},indent=2)+'\n')
 (P/'private'/'per-frame-results.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in rows))
 print(json.dumps(results['test'],indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['train','evaluate','both']);a=ap.parse_args()
 if a.mode in ('train','both'):train()
 if a.mode in ('evaluate','both'):evaluate()
