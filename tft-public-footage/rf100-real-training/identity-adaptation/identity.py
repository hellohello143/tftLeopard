"""Private real-image identity recognition conditioned on source reference boxes.
No test-derived tuning; open-set abstention; no raw public pixels/weights.
"""
from pathlib import Path
import collections,hashlib,json,time,argparse
import numpy as np
from PIL import Image,ImageOps,ImageEnhance
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import sklearn
P=Path(__file__).resolve().parent;D=P.parent
VERSION='rf100-body-oracle-hogcolor-1'
CONF=(.25,.35,.45,.55,.65,.75,.85,.90,.95)
SIM=(0.,.25,.40,.55,.65,.75,.85,.90)
MIN_TOTAL=6;MIN_PER_DATE=2
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(v):v=np.asarray(v,np.float32);return v/max(float(np.linalg.norm(v)),1e-8)
def load_entries(split):
 man={r['local_name']:r for r in json.loads((D/'manifest.json').read_text()) if r['split']==split}
 rows=[]
 for line in (D/'entity-boxes.jsonl').read_text().splitlines():
  r=json.loads(line)
  if r['split']!=split:continue
  m=man[r['local_name']]
  assert m['source_split']=='train' and m['verified'] and m['source_license']=='CC-BY-4.0'
  assert r['source_sha256']==m['image_sha256_from_lfs']
  rows.append(r)
 return rows,man
def get_crop(r,images,variant=0):
 im=images[r['local_name']];w,h=im.size
 cx,cy,bw,bh=[r[k] for k in ('cx','cy','width','height')]
 x0=max(0,round((cx-bw/2)*w));x1=min(w,round((cx+bw/2)*w));y0=max(0,round((cy-bh/2)*h));y1=min(h,round((cy+bh/2)*h))
 # Reference boxes often include health bar. Remove fixed 17% of the top; no predicted class-specific crop.
 y0=min(y1-2,y0+round((y1-y0)*.17));b=im.crop((x0,y0,x1,y1))
 if b.width<2 or b.height<2:raise ValueError('degenerate reference crop')
 if variant==1:b=ImageOps.mirror(b)
 elif variant==2:b=ImageEnhance.Brightness(b).enhance(.82)
 elif variant==3:b=ImageEnhance.Brightness(b).enhance(1.18)
 elif variant==4:
  # deterministic moderate translation/scale robustness without injecting example label context
  a=max(0,b.width//14);q=max(0,b.height//18)
  if b.width-2*a>=2 and b.height-2*q>=2:b=b.crop((a,q,b.width-a,b.height-q))
 return b
def featurize(b):
 w,h=b.size;rgb=np.asarray(b.resize((32,48),Image.Resampling.BILINEAR),np.float32)/255
 hsv=np.asarray(b.resize((32,48),Image.Resampling.BILINEAR).convert('HSV'),np.float32)/255
 g=rgb@np.array([.299,.587,.114],np.float32)
 gy,gx=np.gradient(g);mag=np.hypot(gx,gy);ang=(np.arctan2(gy,gx)+np.pi)%np.pi
 bins=np.floor(ang*9/np.pi).astype(int).clip(0,8)
 hog=[]
 for y in range(0,48,8):
  for x in range(0,32,8):
   cell=np.bincount(bins[y:y+8,x:x+8].ravel(),weights=mag[y:y+8,x:x+8].ravel(),minlength=9)
   hog.extend(norm(cell))
 hist=[]
 for ys,xs in [(slice(0,48),slice(0,32)),(slice(0,24),slice(0,16)),(slice(0,24),slice(16,32)),(slice(24,48),slice(0,16)),(slice(24,48),slice(16,32))]:
  for ch,n in enumerate([12,8,8]):
   a=hsv[ys,xs,ch];ww=np.clip((a*n).astype(int),0,n-1)
   hist.extend(norm(np.bincount(ww.ravel(),minlength=n)))
 # Coarse spatial color and local normalized gray; preserve crop aspect as weak clue.
 color=rgb.reshape(12,4,8,4,3).mean((1,3)).ravel()
 local=(g-g.mean())/max(.05,g.std());gray=local.reshape(12,4,8,4).mean((1,3)).ravel()
 aspect=np.array([min(3,w/h),min(3,h/w)],np.float32)
 return norm(np.concatenate([1.0*norm(hog),1.3*norm(hist),1.0*norm(color),.6*norm(gray),.15*norm(aspect)]))
def verify_images(m):
 ims={}
 for name,r in m.items():
  p=D/'private'/name
  if sha(p)!=r['image_sha256_from_lfs']:raise ValueError('photo hash mismatch')
  ims[name]=Image.open(p).convert('RGB')
 return ims
def train_support(rows,quarantine):
 t=collections.defaultdict(collections.Counter)
 for r in rows:
  if r['label_id'] not in quarantine:t[r['class_name']][r['family_key']]+=1
 return t,sorted(k for k,v in t.items() if sum(v.values())>=MIN_TOTAL and len(v)>=2 and min(v.values())>=MIN_PER_DATE)
def softmax(z):
 z=z-np.max(z,axis=-1,keepdims=True);a=np.exp(z);return a/a.sum(axis=-1,keepdims=True)
def predict(model,X,method):
 labels=model['classes'];sim=X@model['gallery'].T;nearest=sim.max(1)
 if method=='retrieval':
  # date-balanced class score = average of nearest gallery item from each training date.
  out=[]
  for name in labels:
   vals=[]
   for date in sorted(set(model['gallery_date'])):
    mask=(model['gallery_class']==name)&(model['gallery_date']==date)
    if mask.any():vals.append(sim[:,mask].max(1))
   out.append(np.asarray(vals).mean(0))
  pp=softmax(20*np.stack(out,axis=1))
 else:
  z=(X-model['mean'])/model['scale'];pp=softmax(z@model['coef'].T+model['intercept'])
 return pp,nearest
def metrics(pp,sim,labels,actual,threshold,simmin,rows):
 order=np.argsort(-pp,axis=1);pred=labels[order[:,0]];conf=pp[np.arange(len(pp)),order[:,0]]
 actual=np.asarray(actual);known=np.isin(actual,labels);accepted=(conf>=threshold)&(sim>=simmin)
 out=np.where(accepted,pred,'<abstain>')
 def summary(mask):
  v=mask&known;u=mask&~known;a=mask&accepted;correct=a&(actual==pred)
  macro=[]
  for name in labels:
   tp=int((mask&(out==name)&(actual==name)).sum());fp=int((mask&(out==name)&(actual!=name)).sum());fn=int((mask&(out!=name)&(actual==name)).sum())
   if tp+fn:macro.append(2*tp/max(1,2*tp+fp+fn))
  return {'targets':int(mask.sum()),'in_vocab':int(v.sum()),'oov':int(u.sum()),'accepted':int(a.sum()),'correct_accepted_identity':int(correct.sum()),'wrong_accepted_identity':int((a&~(actual==pred)).sum()),'accepted_oov':int((a&u).sum()),'known_accepted':int((a&v).sum()),'known_correct':int(correct.sum()),'raw_known_top1':int((v&(actual==pred)).sum()),'raw_known_top3':int(sum(any(labels[j]==actual[i] for j in order[i,:3]) for i in np.where(v)[0])),'raw_known_top5':int(sum(any(labels[j]==actual[i] for j in order[i,:5]) for i in np.where(v)[0])),'precision_accepted':float(correct.sum()/a.sum()) if a.any() else None,'coverage_all':float(a.sum()/max(1,mask.sum())),'coverage_known':float((a&v).sum()/v.sum()) if v.any() else None,'macro_f1_supported_test_classes':float(np.mean(macro)) if macro else None,'macro_class_count':len(macro),'oov_abstained':int((u&~a).sum())}
 recs=[dict(local_name=r['local_name'],label_id=r['label_id'],actual=str(t),candidate=str(pr),accepted_identity=None if z=='<abstain>' else str(z),p_top=round(float(c),6),gallery_similarity=round(float(s),6),top3=[str(labels[j]) for j in o[:3]]) for r,t,pr,z,c,s,o in zip(rows,actual,pred,out,conf,sim,order)]
 return summary(np.ones(len(actual),bool)),recs,summary
def fit():
 start=time.monotonic();rows,m=load_entries('train');ims=verify_images(m)
 q=json.loads((P/'private/train-identity-quarantine.json').read_text());quarantine={x['label_id'] for x in q}
 support,classes=train_support(rows,quarantine)
 eligible=[r for r in rows if r['class_name'] in classes and r['label_id'] not in quarantine]
 # Gallery retains originals only. Exact crop identity duplicates within same class removed, conflicting exact
 # pixel-identical crops withheld from gallery; date support measured before augmentation.
 groups=collections.defaultdict(list)
 for r in eligible:
  b=get_crop(r,ims);key=(b.size,hashlib.sha256(b.tobytes()).hexdigest());groups[key].append(r)
 kept=[];exact_conflicts=0;duplicate_crops=0
 for g in groups.values():
  if len({r['class_name'] for r in g})>1:exact_conflicts+=len(g);continue
  kept.append(g[0]);duplicate_crops+=len(g)-1
 after,classes=train_support(kept,set());kept=[r for r in kept if r['class_name'] in classes]
 if len(classes)<3:raise ValueError('too few supported classes for identity classifier')
 gallery=np.vstack([featurize(get_crop(r,ims)) for r in kept]);Y=np.asarray([r['class_name'] for r in kept])
 dates=np.asarray([r['family_key'] for r in kept])
 X=np.vstack([featurize(get_crop(r,ims,v)) for r in kept for v in range(5)]);augY=np.repeat(Y,5)
 scaler=StandardScaler().fit(X);cl=LogisticRegression(C=.25,class_weight='balanced',max_iter=800,random_state=6184).fit(scaler.transform(X),augY)
 model={'classes':cl.classes_,'gallery':gallery,'gallery_class':Y,'gallery_date':dates,'mean':scaler.mean_,'scale':scaler.scale_,'coef':cl.coef_,'intercept':cl.intercept_}
 # Separate calibration only. Test crop bytes are not decoded until the checkpoint hash is frozen.
 cal,cm=load_entries('calibration');ci=verify_images(cm);CX=np.vstack([featurize(get_crop(r,ci)) for r in cal]);actual=[r['class_name'] for r in cal];selection={}
 for method in ('retrieval','logistic'):
  pp,sim=predict(model,CX,method);sweep=[];eligible_cfg=[]
  for t in CONF:
   for s in SIM:
    v,_,_=metrics(pp,sim,model['classes'],actual,t,s,cal)
    sweep.append({'confidence_cutoff':t,'similarity_cutoff':s,'metrics':v})
    p=v['precision_accepted'] or 0;oov_rate=v['accepted_oov']/max(1,v['oov'])
    if v['accepted']>=4 and p>=.80 and oov_rate<=.15:
     eligible_cfg.append((v['correct_accepted_identity'],-v['wrong_accepted_identity'],t,s,v))
  if eligible_cfg:
   _,_,t,s,z=max(eligible_cfg,key=lambda v:v[:4]);selection[method]={'confidence_cutoff':t,'similarity_cutoff':s,'selected_calibration':z,'qualifying_config':True,'calibration_table':sweep}
  else:
   z,_,_=metrics(pp,sim,model['classes'],actual,1.01,1.01,cal);selection[method]={'confidence_cutoff':1.01,'similarity_cutoff':1.01,'selected_calibration':z,'qualifying_config':False,'calibration_table':sweep}
 weight=P/'private'/'identity-weights.npz';np.savez_compressed(weight,**model)
 report={'scope':'private real-image oracle-crop experiment only','status':'frozen before test decode','weight_sha256':sha(weight),'feature_version':VERSION,'train_frames':len(m),'train_source_boxes':len(rows),'labels_quarantined_after_train_only_visual_audit':len(quarantine),'supported_class_count':len(classes),'supported_classes':classes,'supported_original_gallery_boxes':len(kept),'class_support_counts_total_only':{k:int((Y==k).sum()) for k in classes},'duplicate_exact_crop_rows_removed':duplicate_crops,'conflicting_exact_crop_rows_removed':exact_conflicts,'augmentations_per_original':5,'classifier_augmented_rows':len(X),'calibration_boxes':len(cal),'calibration_selection_rule':'threshold grid maximizing correct accepted with >=4 accepts, >=80% calibration precision across known/OOV, <=15% calibration OOV acceptance; ties fewer wrong then stricter; otherwise withhold all','calibration':selection,'annotation_hash':sha(D/'entity-boxes.jsonl'),'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__},'elapsed_seconds':round(time.monotonic()-start,3)}
 (P/'training.json').write_text(json.dumps(report,indent=2)+'\n')
 print('frozen',report['weight_sha256'],len(classes),len(kept),{k:(v['confidence_cutoff'],v['similarity_cutoff'],v['selected_calibration']['correct_accepted_identity']) for k,v in selection.items()},flush=True)
def evaluate():
 r=json.loads((P/'training.json').read_text());p=P/'private'/'identity-weights.npz'
 assert sha(p)==r['weight_sha256'] and sha(D/'entity-boxes.jsonl')==r['annotation_hash']
 with np.load(p,allow_pickle=False) as m:model={k:m[k] for k in m.files}
 test,tm=load_entries('test');images=verify_images(tm);X=np.vstack([featurize(get_crop(x,images)) for x in test]);act=[x['class_name'] for x in test];report={};detail=[]
 for method in ('retrieval','logistic'):
  pp,sim=predict(model,X,method);cfg=r['calibration'][method]
  v,rr,summarize=metrics(pp,sim,model['classes'],act,cfg['confidence_cutoff'],cfg['similarity_cutoff'],test)
  bydate={k:summarize(np.array([x['family_key']==k for x in test])) for k in sorted({x['family_key'] for x in test})}
  size=[x['width']*x['height']*640*640 for x in test]
  bysize={k:summarize(np.array([lo<=a<hi for a in size])) for k,lo,hi in [('small',0,1200),('medium',1200,2400),('large',2400,float('inf'))]}
  report[method]={'overall':v,'by_date_family':bydate,'by_reference_box_area_px':bysize}
  detail.extend(dict(x,method=method) for x in rr)
 out={'test_boxes':len(test),'test_images':len(tm),'scope':'oracle reference boxes; identity not full-frame/end-to-end recognition; source label-relative','results':report,'limitations':['few training source dates and unknown match IDs; temporally adjacent crops can repeat units','only ten eligible identity classes, all other source classes OOV','historical 640x640 compressed benchmark, not new footage','reference identities noisy; two suspect train labels quarantined before fitting; test labels source-only, not independent identity adjudication','thresholds calibrated on one date group with very small samples']}
 (P/'results.json').write_text(json.dumps(out,indent=2)+'\n');(P/'private'/'per-box-predictions.json').write_text(json.dumps(detail,indent=2)+'\n');print(json.dumps({k:v['overall'] for k,v in report.items()},indent=2),flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['fit','evaluate','both']);a=ap.parse_args()
 if a.mode in ('fit','both'):fit()
 if a.mode in ('evaluate','both'):evaluate()
