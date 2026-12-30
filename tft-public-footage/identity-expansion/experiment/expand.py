"""New composite-only expanded identity experiment; no previous real-frame training.
Independent filename family splits; real examples evaluation-only; reference-box oracle crops.
"""
import argparse,collections,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps,ImageEnhance
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import ExtraTreesClassifier
import sklearn
P=Path(__file__).resolve().parent;D=P.parent;ROOT=D.parents[1];OLD=ROOT/'tft-public-footage/rf100-real-training';sys.path.insert(0,str(OLD/'identity-adaptation'))
from identity import featurize,norm,metrics,softmax
OUT=P;STRESS=False
MIN_TOTAL=4;MIN_FAMILIES=2;CONF=(.15,.25,.35,.45,.55,.65,.75,.85,.95);SIM=(0.,.35,.50,.65,.75,.85,.90)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_part(split):
 if split=='seen_real_eval':
  base=OLD;man={r['local_name']:r for r in json.loads((base/'manifest.json').read_text()) if r['split']=='test'};source=base/'entity-boxes.jsonl';source_role='test'
 else:
  base=D;man={r['local_name']:r for r in json.loads((base/'manifest.json').read_text()) if r['split']==split and r['verified']};source=base/'boxes.jsonl';source_role=split
 rows=[]
 for line in source.read_text().splitlines():
  x=json.loads(line)
  if x['split']!=source_role or x['local_name'] not in man:continue
  r=man[x['local_name']]
  if split in ('train','calibration','composite_test'):assert r['source_split']=='train'
  assert x['source_sha256']==r['image_sha256_from_lfs'] and r['source_license']=='CC-BY-4.0'
  x=dict(x,domain=x.get('domain','real_seen_historical'),partition=split)
  rows.append(x)
 images={}
 for k,r in man.items():
  f=base/'private'/k
  if sha(f)!=r['image_sha256_from_lfs']:raise ValueError('source hash mismatch')
  images[k]=Image.open(f).convert('RGB')
 return rows,images,man
def crop(row,images):
 im=images[row['local_name']];w,h=im.size;cx,cy,bw,bh=[row[k] for k in ('cx','cy','width','height')]
 x0=max(0,round((cx-bw/2)*w));x1=min(w,round((cx+bw/2)*w));y0=max(0,round((cy-bh/2)*h));y1=min(h,round((cy+bh/2)*h))
 if x1-x0<2 or y1-y0<2:raise ValueError('degenerate')
 return im.crop((x0,y0,x1,y1))
def digest(b):return hashlib.sha256(str(b.size).encode()+b.tobytes()).hexdigest()
def encode(b,variant=0):
 if variant==1:b=ImageOps.mirror(b)
 if variant==2:b=ImageEnhance.Brightness(b).enhance(.80)
 if variant==3:b=ImageEnhance.Brightness(b).enhance(1.20)
 if variant==4:b=ImageEnhance.Color(b).enhance(.60)
 if variant==5:
  a=max(0,b.width//16);q=max(0,b.height//18)
  if b.width-2*a>=2 and b.height-2*q>=3:b=b.crop((a,q,b.width-a,b.height-q))
 body=b.crop((0,min(b.height-2,round(.17*b.height)),b.width,b.height))
 # two fixed complementary views: body-focused and full annotation crop.
 return norm(np.concatenate([.8*featurize(b),1.2*featurize(body)]))
def support(rows):
 cc=collections.defaultdict(collections.Counter)
 for r in rows:cc[r['class_name']][r['family_key']]+=1
 return cc,sorted(k for k,v in cc.items() if sum(v.values())>=MIN_TOTAL and len(v)>=MIN_FAMILIES)
def predict(model,X,method):
 labels=model['classes'];sim=X@model['gallery'].T;nearest=sim.max(1)
 if method=='retrieval':
  # Rank each class by up to three distinct reference crops. Avoid one gallery outlier.
  scores=[]
  for name in labels:
   v=sim[:,model['gallery_class']==name];top=np.sort(v,axis=1)[:,-min(3,v.shape[1]):]
   scores.append(top.mean(1))
  return softmax(24*np.stack(scores,axis=1)),nearest
 z=(X-model['mean'])/model['scale'];log=softmax(z@model['coef'].T+model['intercept'])
 if method=='logistic':return log,nearest
 retr,_=predict(model,X,'retrieval');return (log+retr)/2,nearest
def metrics_full(model,X,rows,method,cfg):
 pp,sim=predict(model,X,method);actual=[r['class_name'] for r in rows]
 v,detail,summarize=metrics(pp,sim,model['classes'],actual,cfg['confidence_cutoff'],cfg['similarity_cutoff'],rows)
 labels=set(model['classes']);known=[r for r in detail if r['actual'] in labels];scores=[]
 for k in sorted({r['actual'] for r in known}):
  tp=sum(r['actual']==k==r['candidate'] for r in known);fp=sum(r['actual']!=k==r['candidate'] for r in known);fn=sum(r['actual']==k!=r['candidate'] for r in known)
  scores.append(2*tp/max(1,2*tp+fp+fn))
 v['raw_known_only_macro_f1']=float(np.mean(scores)) if scores else None
 return v,detail,summarize
def train():
 start=time.monotonic()
 tr,ti,tm=load_part('train');ca,ci,cm=load_part('calibration')
 # Dedup from scope-authorized source crops before model fitting; test pixels NOT opened in train.
 # Date/background family-disjoint by selection; exact cross-role crop duplicate check after freeze.
 # Preserve test metrics and report exact cross-role crop collisions as withheld from clean sensitivity.
 quarantine={}
 qp=P/'private'/'train-quarantine.json'
 if qp.exists():quarantine={x['label_id']:x for x in json.loads(qp.read_text())}
 cs={digest(crop(x,ci)) for x in ca};groups=collections.defaultdict(list)
 for x in tr:
  if x['label_id'] not in quarantine:groups[digest(crop(x,ti))].append(x)
 eligible=[];dupes=0;conflicts=0;cal_collisions=0
 for k,g in groups.items():
  if k in cs:cal_collisions+=len(g);continue
  if len({x['class_name'] for x in g})>1:conflicts+=len(g);continue
  eligible.append(g[0]);dupes+=len(g)-1
 counts,classes=support(eligible)
 withheld=[]
 if STRESS:
  # Predeclared before any predictions: eight lowest support classes held out, ties hash class name.
  withheld=sorted(classes,key=lambda k:(sum(counts[k].values()),hashlib.sha256(('oov-stress-v1:'+k).encode()).hexdigest()))[:8]
  classes=[k for k in classes if k not in withheld]
 eligible=[x for x in eligible if x['class_name'] in classes]
 if len(classes)<10:raise ValueError('not enough multiclass support')
 gallery=np.vstack([encode(crop(x,ti)) for x in eligible]);Y=np.array([x['class_name'] for x in eligible]);gallery_digest=np.array([digest(crop(x,ti)) for x in eligible])
 X=np.vstack([encode(crop(x,ti),v) for x in eligible for v in range(6)]);augY=np.repeat(Y,6)
 scaler=StandardScaler().fit(X);cl=LogisticRegression(C=.25,class_weight='balanced',max_iter=1100,random_state=4411).fit(scaler.transform(X),augY)
 model={'classes':cl.classes_,'gallery':gallery,'gallery_class':Y,'gallery_digest':gallery_digest,'calibration_digest':np.array(sorted(cs)),'mean':scaler.mean_,'scale':scaler.scale_,'coef':cl.coef_,'intercept':cl.intercept_}
 CX=np.vstack([encode(crop(x,ci)) for x in ca]);actual=[x['class_name'] for x in ca];selection={}
 for method in ('retrieval','logistic','consensus'):
  pp,sim=predict(model,CX,method);table=[];candidates=[]
  for t in CONF:
   for q in SIM:
    v,_,_=metrics(pp,sim,model['classes'],actual,t,q,ca);table.append({'confidence_cutoff':t,'similarity_cutoff':q,'metrics':v})
    p=v['precision_accepted'] or 0.;oov_rate=v['accepted_oov']/max(1,v['oov'])
    if v['accepted']>=8 and p>=.80 and oov_rate<=.15:
     candidates.append((v['correct_accepted_identity'],-v['wrong_accepted_identity'],t,q,v))
  if candidates:
   _,_,t,s,v=max(candidates,key=lambda x:x[:4]);selection[method]=dict(confidence_cutoff=t,similarity_cutoff=s,qualifying_config=True,selected_calibration=v,calibration_table=table)
  else:
   v,_,_=metrics(pp,sim,model['classes'],actual,1.01,1.01,ca);selection[method]=dict(confidence_cutoff=1.01,similarity_cutoff=1.01,qualifying_config=False,selected_calibration=v,calibration_table=table)
 OUT.joinpath('private').mkdir(parents=True,exist_ok=True);weight=OUT/'private'/'composite-identity.npz';np.savez_compressed(weight,**model)
 report={'status':'frozen before decoding any test/real-evaluation image','scope':'new composite/isolated source-train still identity fitting only; no old 49 or prior24 source bytes used for training','train_images':len(tm),'train_reference_boxes':len(tr),'source_label_audit_quarantined':len(quarantine),'duplicate_train_crop_rows_removed':dupes,'conflicting_train_crop_rows_removed':conflicts,'exact_train_cal_crop_conflicts_removed':cal_collisions,'supported_classes':classes,'oov_stress_withheld_classes':withheld,'gallery_original_boxes':len(eligible),'augmented_feature_rows':len(X),'class_support_counts':dict(collections.Counter(Y)),'calibration_images':len(cm),'calibration_boxes':len(ca),'threshold_policy':'max correct accepted subject to min8 accepts, >=80% precision including OOV, <=15% OOV acceptance, ties fewer wrong then stricter; if unsupported/failed withhold all. OOV risk unverified when calibration OOV count <5.','calibration':selection,'weights_sha256':sha(weight),'dataset_labels_sha256':sha(D/'boxes.jsonl'),'elapsed_seconds':round(time.monotonic()-start,3),'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__}}
 (OUT/'training.json').write_text(json.dumps(report,indent=2)+'\n');print('frozen',len(classes),len(eligible),report['weights_sha256'],{k:(v['confidence_cutoff'],v['similarity_cutoff'],v['selected_calibration']['correct_accepted_identity']) for k,v in selection.items()},flush=True)
def evaluate():
 meta=json.loads((OUT/'training.json').read_text());w=OUT/'private'/'composite-identity.npz';assert sha(w)==meta['weights_sha256'] and sha(D/'boxes.jsonl')==meta['dataset_labels_sha256']
 with np.load(w,allow_pickle=False) as q:model={k:q[k] for k in q.files}
 report={};detail=[]
 for split in ('composite_test','fresh_exact_real_eval','seen_real_eval'):
  rows,im,man=load_part(split)
  if not rows:continue
  # Fresh exact real frames manually vetted as true full-client screenshot by audit file.
  if split=='fresh_exact_real_eval':
   keep=set(json.loads((P/'private'/'fresh-screen-review.json').read_text())['usable_local_names'])
   rows=[r for r in rows if r['local_name'] in keep];man={k:v for k,v in man.items() if k in keep}
   if not rows:continue
  X=np.vstack([encode(crop(x,im)) for x in rows]);digs=np.array([digest(crop(r,im)) for r in rows]);dup=np.isin(digs,model['gallery_digest'])|np.isin(digs,model['calibration_digest']);rr={}
  for method in ('retrieval','logistic','consensus'):
   q,det,summ=metrics_full(model,X,rows,method,meta['calibration'][method])
   dd={k:summ(np.array([x['domain']==k for x in rows])) for k in sorted({x['domain'] for x in rows})}
   rr[method]={'overall':q,'by_domain':dd,'exact_crop_disjoint_sensitivity':summ(~dup)}
   detail.extend(dict(z,split=split,method=method) for z in det)
  report[split]={'reference_boxes':len(rows),'source_images':len(man),'exact_gallery_or_cal_crop_duplicates':int(dup.sum()),'results':rr}
 (OUT/'results.json').write_text(json.dumps({'scope':'oracle reference-box identity only, composite domain and historical real diagnostics separate','results':report},indent=2)+'\n');(OUT/'private/per-box.json').write_text(json.dumps(detail,indent=2)+'\n');print(json.dumps({s:{k:v['overall'] for k,v in z['results'].items()} for s,z in report.items()},indent=2),flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['train','evaluate','both']);ap.add_argument('--oov-stress',action='store_true');a=ap.parse_args()
 STRESS=a.oov_stress;OUT=P/'stress' if STRESS else P
 if a.mode in ['train','both']:train()
 if a.mode in ['evaluate','both']:evaluate()
