"""Original generated slot-validity training and fresh holdout; no game assets."""
import argparse, hashlib, json, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from sklearn.ensemble import ExtraTreesClassifier
import sklearn

PIN={
 "item_localize.py":"9b7b984e664256ce64cc3d392807723385accec625220da485687d2a0e806154",
 "weights.py":"9900313c08510b37c2adeb86f7fd39b5da3f9cd72ec393039d48710f576a3344",
 "item_synthetic.py":"932b92dddbf690260475d0a388e4a16c18622162a2fb0aba77b56ac87a813053",
 "items_weights.npz":"690ed099a54469cd1183cf06f4db86a0bbce4822d3a68d5bd74681001f5f5e5c",
}
STATES=('empty','occupied','unknown')
PARAM=dict(n_estimators=64,max_depth=14,min_samples_leaf=3,n_jobs=2,
           random_state=32831,class_weight='balanced')
GRID=[i/10 for i in range(10)]+[.95,1.01]

def chroma(rgb,s):
 if s==1:return rgb
 a=rgb.astype(np.float32)
 g=(.2126*a[...,0]+.7152*a[...,1]+.0722*a[...,2])[...,None]
 return np.clip(np.rint(g+s*(a-g)),0,255).astype(np.uint8)

def fixture(seed):
 """New independently written decorative drawer renderer. Ground truth by construction."""
 rng=np.random.default_rng(seed)
 W,H=420,280
 bg=rng.integers(24,91,3)
 xy=rng.normal(0,3,(H,W,1)) + np.sin(np.arange(H)[:,None,None]/12)*7
 img=Image.fromarray(np.clip(bg+xy,0,255).astype(np.uint8))
 d=ImageDraw.Draw(img); hints=[]
 colors=lambda lo,hi: tuple(map(int,rng.integers(lo,hi,3)))
 for col in range(3):
  s=int(rng.integers(10,30)); gap=int(rng.integers(2,9))
  x=50+col*120+int(rng.integers(-7,8)); gy=32+int(rng.integers(-9,10))
  h=4*(s+gap)-gap
  d.rectangle((x-9,gy-8,x+s+8,gy+h+6),fill=(18,20,29),outline=colors(36,75))
  d.line((x-8,gy-6,x-8,gy+h+4),fill=colors(70,120),width=2)
  labels=np.roll(np.array(STATES*4),col)[:4]
  # Balance exactly four labels each scene by random whole-scene permutation below.
  if col==0:all_labels=rng.permutation(np.repeat(STATES,4))
  labels=all_labels[col*4:(col+1)*4]
  for i,label in enumerate(labels):
   y=gy+i*(s+gap); b=[x,y,x+s,y+s]
   d.rectangle((x,y,x+s-1,y+s-1),fill=colors(12,55),outline=colors(50,115),width=1)
   m=max(2,s//5); c=x+s//2; cy=y+s//2
   if label!='empty':
    # Original angular mark with fine interior strokes instead of earlier rings.
    d.polygon([(c,y+m),(x+s-m-1,cy-1),(c+1,y+s-m-1),(x+m,cy+1)],
              fill=colors(58,185),outline=colors(110,245))
    d.line([(x+m,y+m),(c,cy),(x+s-m-1,y+m)],fill=colors(120,250),width=max(1,s//11))
    d.line([(x+m,y+s-m-2),(x+s-m-1,y+s-m-2)],fill=colors(95,230),width=1)
   else:
    if i%3==0: d.line((x+m,cy,x+s-m-1,cy),fill=colors(35,75),width=1)
   if label=='unknown':
    mode=int(rng.integers(0,3)); color=colors(26,113); edge=colors(73,161)
    if mode==0: # opaque diagonal badge
     d.polygon([(x,y),(x+s-1,y),(x+s-1,y+int(.78*s)),(x,y+s-1)],fill=color)
     d.line((x,y+s-1,x+s-1,y+int(.78*s)),fill=edge,width=1)
    elif mode==1: # opaque horizontal banner
     d.rectangle((x,y,x+s-1,y+int(.75*s)),fill=color,outline=edge,width=1)
    else: # opaque vertical overlay with sparse hatching
     d.rectangle((x+int(.19*s),y,x+s-1,y+s-1),fill=color)
     for j in range(y+2,y+s-1,max(2,s//5)):
      d.line((x+int(.19*s),j,x+s-1,j),fill=edge,width=1)
   ddx,ddy=map(int,rng.integers(-2,3,2)); q=s*float(rng.uniform(.9,1.2))
   cx=x+s/2+ddx; cy=y+s/2+ddy
   hints.append(dict(hint_id=f'{col}:{i}',hint_xyxy=[cx-q/2,cy-q/2,cx+q/2,cy+q/2],
                     slot_kind='unknown',geometry_verified=True,truth_state=str(label),truth_xyxy=b))
 return np.asarray(img),hints

def states(probs,cut):
 idx=probs.argmax(1)
 return np.where(probs.max(1)>=cut,idx,2)

class Gate:
 """Experimental wrapper; forcing unknown is a decision, not calibrated probability."""
 def __init__(self,clf,binary,threshold):
  self.clf,self.binary,self.threshold=clf,binary,threshold
 def predict_proba(self,x):
  p=self.clf.predict_proba(x)
  score=(1-p[:,2] if self.binary is None else self.binary.predict_proba(x)[:,1])
  p[score<self.threshold]=[0,0,1]
  return p

def confusion(y,p):
 m=np.bincount(np.asarray(y)*3+np.asarray(p),minlength=9).reshape(3,3)
 return m

def choose(groups,score_name):
 options=[]
 for t in GRID:
  joint=wrong_e=wrong_o=0; ok=True; per=[]
  for name,g in groups.items():
   yp=np.where(g[score_name]>=t,g['aug'],2)
   m=confusion(g['y'],yp); b=confusion(g['y'],g['base'])
   ok &= bool(m[2,0]<=b[2,0] and m[2,1]<=b[2,1])
   joint+=int(m[0,0]+m[1,1]);wrong_e+=int(m[2,0]);wrong_o+=int(m[2,1])
   per.append({'group':name,'baseline_confusion':b.tolist(),'guard_confusion':m.tolist()})
  if ok:options.append((joint,t,wrong_e,wrong_o,per))
 if not options:raise RuntimeError('all-abstain should be feasible')
 best=max(options,key=lambda item:item[:2])
 return {'threshold':best[1],'correct_visible':best[0],
         'unknown_to_empty':best[2],'unknown_to_occupied':best[3],
         'feasible_thresholds':[o[1] for o in options],'groups':best[4]}

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--item-source',type=Path,required=True)
 ap.add_argument('--out',type=Path,required=True)
 a=ap.parse_args()
 if a.out.exists():raise ValueError('refuse existing output')
 for name,sha in PIN.items():
  if hashlib.sha256((a.item_source/name).read_bytes()).hexdigest()!=sha:raise ValueError('source pin mismatch '+name)
 sys.path.insert(0,str(a.item_source.resolve()))
 from item_localize import features,predict_many,iou
 from item_synthetic import draw_scene
 from weights import load,encode,FrozenForest
 baseline,cut=load(a.item_source/'items_weights.npz')
 X=[]; y=[]
 for i in range(360):
  im,hs=draw_scene(1000000+i)
  im=chroma(im,(0,.25,1,1)[i%4])
  for h in hs:
   f=features(im,h,cache_channels=True)
   if f is not None:X.append(f);y.append(STATES.index(h['truth_state']))
  if (i+1)%90==0:print('training features',i+1,len(y),flush=True)
 X=np.stack(X);y=np.asarray(y)
 multi=ExtraTreesClassifier(**PARAM).fit(X,y)
 binary=ExtraTreesClassifier(**PARAM).fit(X,(y!=2).astype(int))
 assert multi.classes_.tolist()==[0,1,2] and binary.classes_.tolist()==[0,1]
 clf=FrozenForest(encode(multi,'clf'),'clf')
 gate=FrozenForest(encode(binary,'gate'),'gate')
 # Distinct calibration seeds and only original generator; no independent holdout creation yet.
 cal={}
 for j,(profile,s) in enumerate((p,s) for p in ('train','challenge') for s in (1,.25,0)):
  name=f'{profile}:chroma{s}'; gx=[];gy=[]
  for i in range(18):
   im,hs=draw_scene(9950100+100*j+i,profile);im=chroma(im,s)
   for h in hs:
    f=features(im,h,cache_channels=True)
    if f is not None:gx.append(f);gy.append(STATES.index(h['truth_state']))
  gx=np.stack(gx); yp=clf.predict_proba(gx)
  cal[name]={'y':np.asarray(gy),'base':states(baseline['classifier'].predict_proba(gx),cut),
             'aug':states(yp,cut),'scalar':1-yp[:,2],'learned':gate.predict_proba(gx)[:,1]}
  print('calibration',name,len(gy),flush=True)
 chosen={k:choose(cal,k) for k in ('scalar','learned')}
 print('FROZEN thresholds', {k:v['threshold'] for k,v in chosen.items()},flush=True)
 models={'frozen':baseline,
         'augmented':dict(classifier=clf,regressor=baseline['regressor']),
         'scalar_guard':dict(classifier=Gate(clf,None,chosen['scalar']['threshold']),regressor=baseline['regressor']),
         'validity_gate':dict(classifier=Gate(clf,gate,chosen['learned']['threshold']),regressor=baseline['regressor'])}
 result={'scope':'generated only; no real accuracy or canonical occupancy/identity',
         'pin':PIN,'train':{'scenes':360,'slots_each_fit':len(y),'counts':dict(zip(STATES,np.bincount(y,minlength=3).tolist())),
                            'features':int(X.shape[1]),'hyperparams':PARAM,'cutoff':cut,
                            'binary_gate_additional_trees':64,'regressor_unchanged':True,
                            'numpy':np.__version__,'sklearn':sklearn.__version__},
         'calibration':{'scenes_per_group':18,'threshold_grid':GRID,
                        'rows_total':sum(len(v['y']) for v in cal.values()),'selection':chosen},
         'conditions':{}}
 plan=[('independent_color',9960100,40,1,'independent'),
       ('independent_low_chroma',9960100,40,.25,'independent'),
       ('independent_gray',9960100,40,0,'independent'),
       ('legacy_color',9970100,24,1,'train'),
       ('legacy_shift_color',9970200,24,1,'challenge')]
 for group,start,n,s,kind in plan:
  cm={k:np.zeros((3,3),dtype=int) for k in models};joint={k:0 for k in models};times={k:[] for k in models}
  for i in range(n):
   im,hs=fixture(start+i) if kind=='independent' else draw_scene(start+i,kind)
   im=chroma(im,s);hints=[{k:v for k,v in h.items() if not k.startswith('truth_')} for h in hs]
   names=list(models);z=i%len(names);names=names[z:]+names[:z]
   for name in names:
    start_ns=time.perf_counter_ns();pred=predict_many(im,hints,models[name],cut,cache_channels=True)
    times[name].append((time.perf_counter_ns()-start_ns)/1e6)
    for h,r in zip(hs,pred):
     t=STATES.index(h['truth_state']);p=STATES.index(r['proposed_state'])
     cm[name][t,p]+=1
     joint[name]+=int(t<2 and t==p and iou(h['truth_xyxy'],r['candidate_bbox_xyxy'])>=.5)
  stats={}
  for name,m in cm.items():
   visible=int(m[:2].sum()); unknown=int(m[2].sum())
   fs=2*m.diagonal()/np.maximum(1,m.sum(0)+m.sum(1))
   stats[name]={'confusion':m.tolist(),'rows':int(m.sum()),'macro_f1':float(fs.mean()),
                'visible_correct':int(m[0,0]+m[1,1]),'visible_total':visible,
                'unknown_to_empty':int(m[2,0]),'unknown_to_occupied':int(m[2,1]),'unknown_total':unknown,
                'visible_state_box_joint':joint[name],
                'p50_p95_ms':[float(v) for v in np.percentile(times[name],[50,95])]}
  result['conditions'][group]={'seed_start':start,'scenes':n,'paired_views':kind=='independent','results':stats}
  print(group,{k:(round(v['macro_f1'],4),v['visible_correct'],v['unknown_to_empty'],v['unknown_to_occupied']) for k,v in stats.items()},flush=True)
 with a.out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')

if __name__=='__main__':main()
