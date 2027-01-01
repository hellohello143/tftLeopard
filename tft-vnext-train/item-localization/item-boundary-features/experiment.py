"""Generated item-state experiment with local boundary evidence; no actual TFT assets."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from sklearn.ensemble import ExtraTreesClassifier
import sklearn

PIN={
 'item_localize.py':'9b7b984e664256ce64cc3d392807723385accec625220da485687d2a0e806154',
 'weights.py':'9900313c08510b37c2adeb86f7fd39b5da3f9cd72ec393039d48710f576a3344',
 'item_synthetic.py':'932b92dddbf690260475d0a388e4a16c18622162a2fb0aba77b56ac87a813053',
 'items_weights.npz':'690ed099a54469cd1183cf06f4db86a0bbce4822d3a68d5bd74681001f5f5e5c',
}
STATES=('empty','occupied','unknown')
PARAM=dict(n_estimators=64,max_depth=14,min_samples_leaf=3,n_jobs=2,random_state=32831,class_weight='balanced')

def chroma(rgb,s):
 if s==1:return rgb
 a=rgb.astype(np.float32)
 g=(.2126*a[...,0]+.7152*a[...,1]+.0722*a[...,2])[...,None]
 return np.clip(np.rint(g+s*(a-g)),0,255).astype(np.uint8)

def boundary(rgb,hint,roi):
 """40 descriptors from expanded rough slot ROI, no true geometry or labels."""
 b=hint['hint_xyxy'];w=b[2]-b[0];h=b[3]-b[1]
 a=roi(rgb,[b[0]-.4*w,b[1]-.4*h,b[2]+.4*w,b[3]+.4*h])
 if a is None:return None
 l=a.mean(2)
 out=[]
 # Orient each side inward and use the central 60% along that side.
 # Expected boundary around coordinate 5 in expanded 24-pixel raster.
 for oriented in (l,l[::-1],l.T,l.T[::-1]):
  d=np.diff(oriented[:,5:19],axis=0)
  band=d[1:10]
  strength=np.abs(band).mean(1)
  index=int(np.argmax(strength));line=band[index];mag=np.abs(line)
  q=np.array([m.mean() for m in np.array_split(mag,4)])
  out.extend([float(mag.mean()),float(mag.std()),float((mag>.035).mean()),
              float((mag>.08).mean()),float(q.min()),float(q.max()),
              float(abs(line.mean())),float((index+1-5)/8)])
 # Interior lines: strongest normal gradient, support, coherence and concentration.
 for oriented in (l,l.T):
  d=np.diff(oriented[5:19,5:19],axis=0)
  mag=np.abs(d)
  line=mag[int(np.argmax(mag.mean(1)))]
  out.extend([float(line.mean()),float((line>.06).mean()),
              float(np.abs(d[int(np.argmax(mag.mean(1)))].mean())),
              float(line.mean()/(mag.mean()+1e-5))])
 assert len(out)==40 and np.isfinite(out).all()
 return np.asarray(out,np.float32)

class PrefixRegressor:
 def __init__(self,model):self.model=model
 def predict(self,x):return self.model.predict(x[:,:115])

def fixture(seed):
 """Independent original paired tile renderer, explicit edge/central occluders."""
 rng=np.random.default_rng(seed)
 W,H=460,260
 low=rng.integers(18,76,3)
 gradient=np.cos(np.arange(W)[None,:,None]/30)*9+np.sin(np.arange(H)[:,None,None]/20)*8
 img=Image.fromarray(np.clip(low+gradient+rng.normal(0,3,(H,W,1)),0,255).astype(np.uint8))
 d=ImageDraw.Draw(img); hints=[]
 col=lambda lo,hi:tuple(map(int,rng.integers(lo,hi,3)))
 labels=rng.permutation(np.repeat(STATES,4));occlusions=iter(rng.permutation(['edge','edge','center','center']))
 for group in range(6):
  s=int(rng.integers(13,30)); gap=int(rng.integers(2,9))
  x=35+(group%3)*145+int(rng.integers(-9,10)); y=42+(group//3)*109+int(rng.integers(-9,10))
  span=2*s+gap
  d.polygon([(x-7,y-3),(x-3,y-7),(x+span+4,y-7),(x+span+7,y-3),
             (x+span+7,y+s+4),(x-7,y+s+4)],fill=col(12,35),outline=col(52,112))
  for i in range(2):
   xx=x+i*(s+gap); label=str(labels[group*2+i]);b=[xx,y,xx+s,y+s]
   # Beveled corners and nonuniform framed edges, unlike earlier renderer.
   d.polygon([(xx+2,y),(xx+s-3,y),(xx+s-1,y+2),(xx+s-1,y+s-3),
              (xx+s-3,y+s-1),(xx+2,y+s-1),(xx,y+s-3),(xx,y+2)],fill=col(17,57),outline=col(70,154))
   m=max(2,s//5); cx=xx+s//2; cy=y+s//2
   if label!='empty':
    # Invented fan symbol and mini checkers; no game visual references.
    d.polygon([(xx+m,cy),(cx,y+m),(xx+s-m-1,cy),(cx,y+s-m-1)],fill=col(74,195))
    for delta in (-1,1):
     d.line((cx,y+m,cx+delta*(s//3),y+s-m-1),fill=col(120,244),width=max(1,s//12))
    t=max(1,s//7)
    d.rectangle((cx-t,cy-t,cx,cy),fill=col(110,240))
    d.rectangle((cx,cy,cx+t,cy+t),fill=col(100,228))
   elif i==0:
    d.arc((xx+m,y+m,xx+s-m-1,y+s-m-1),0,240,fill=col(31,69),width=1)
   cover=None
   if label=='unknown':
    cover=str(next(occlusions)); color=col(36,116)
    if cover=='edge':
     if group%2:
      d.rectangle((xx,y-1,xx+int(.75*s),y+s-1),fill=color)
      d.line((xx+int(.75*s),y,xx+int(.75*s),y+s-1),fill=col(84,150),width=1)
     else:
      d.rectangle((xx-1,y,xx+s-1,y+int(.72*s)),fill=color)
      d.line((xx,y+int(.72*s),xx+s-1,y+int(.72*s)),fill=col(82,151),width=1)
    else:
     # Opaque center obstruction leaves perimeter largely intact.
     margin=max(1,s//10)
     d.rectangle((xx+margin,y+margin,xx+s-margin-1,y+s-margin-1),fill=color)
     d.line((xx+margin,y+margin,xx+s-margin-1,y+s-margin-1),fill=col(78,156),width=1)
   dx,dy=map(int,rng.integers(-2,3,2)); hs=s*float(rng.uniform(.9,1.16))
   tx=xx+s/2+dx;ty=y+s/2+dy
   hints.append(dict(hint_id=f'{group}:{i}',hint_xyxy=[tx-hs/2,ty-hs/2,tx+hs/2,ty+hs/2],
                     slot_kind='unknown',geometry_verified=True,truth_state=label,
                     truth_xyxy=b,truth_cover=cover))
 return np.asarray(img),hints

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--item-source',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args()
 if a.out.exists():raise ValueError('refuse existing output')
 for name,sha in PIN.items():
  if hashlib.sha256((a.item_source/name).read_bytes()).hexdigest()!=sha:raise ValueError('source pin mismatch '+name)
 sys.path.insert(0,str(a.item_source.resolve()))
 import item_localize as loc
 from item_synthetic import draw_scene
 from weights import load,encode,FrozenForest
 base_features=loc.features
 def plus(rgb,hint,*,cache_channels=False):
  f=base_features(rgb,hint,cache_channels=cache_channels)
  if f is None:return None
  more=boundary(rgb,hint,loc.roi)
  if more is None:return None
  return np.concatenate((f,more))
 def prediction(im,hints,model,cut,extended):
  if extended:loc.features=plus
  try:return loc.predict_many(im,hints,model,cut,cache_channels=True)
  finally:loc.features=base_features
 baseline,cut=load(a.item_source/'items_weights.npz')
 rows=[];y=[]
 for i in range(360):
  im,hs=draw_scene(1000000+i);im=chroma(im,(0,.25,1,1)[i%4])
  for h in hs:
   f=plus(im,{'hint_xyxy':h['hint_xyxy']},cache_channels=True)
   if f is not None:rows.append(f);y.append(STATES.index(h['truth_state']))
  if (i+1)%90==0:print('training features',i+1,len(y),flush=True)
 X=np.stack(rows);y=np.asarray(y);assert X.shape[1]==155
 models={'frozen':baseline}
 for key,feat in [('matched_augmented',X[:,:115]),('boundary_augmented',X)]:
  c=ExtraTreesClassifier(**PARAM).fit(feat,y)
  models[key]=dict(classifier=FrozenForest(encode(c,'clf'),'clf'),
                   regressor=PrefixRegressor(baseline['regressor']) if key=='boundary_augmented' else baseline['regressor'])
 result={'scope':'generated only; no actual TFT accuracy, canonical occupancy or identity',
         'pin':PIN,'train':{'scenes':360,'slots_each_fit':len(y),'counts':dict(zip(STATES,np.bincount(y,minlength=3).tolist())),
                          'feature_counts':[115,155],'params':PARAM,'cutoff':cut,'regressor_original_prefix_only':True,
                          'numpy':np.__version__,'sklearn':sklearn.__version__},'conditions':{}}
 plan=[('cal_original_color',9980100,12,1,'train'),
       ('cal_original_shift',9980200,12,1,'challenge'),
       ('independent_color',9990100,40,1,'independent'),
       ('independent_low_chroma',9990100,40,.25,'independent'),
       ('independent_gray',9990100,40,0,'independent'),
       ('legacy_color',10000100,24,1,'train'),
       ('legacy_shift_color',10000200,24,1,'challenge')]
 for name,start,count,s,kind in plan:
  cm={k:np.zeros((3,3),dtype=int) for k in models};joint={k:0 for k in models};time_ms={k:[] for k in models}
  cover={k:{c:np.zeros(3,dtype=int) for c in ('edge','center')} for k in models}
  for i in range(count):
   im,hs=fixture(start+i) if kind=='independent' else draw_scene(start+i,kind)
   im=chroma(im,s);hints=[{k:v for k,v in h.items() if not k.startswith('truth_')} for h in hs]
   keys=list(models);z=i%len(keys);keys=keys[z:]+keys[:z]
   for key in keys:
    begin=time.perf_counter_ns()
    pred=prediction(im,hints,models[key],cut,key=='boundary_augmented')
    time_ms[key].append((time.perf_counter_ns()-begin)/1e6)
    for h,r in zip(hs,pred):
     t=STATES.index(h['truth_state']);q=STATES.index(r['proposed_state'])
     cm[key][t,q]+=1
     joint[key]+=int(t<2 and t==q and loc.iou(h['truth_xyxy'],r['candidate_bbox_xyxy'])>=.5)
     typ=h.get('truth_cover')
     if typ is not None:cover[key][typ][q]+=1
  data={}
  for key,m in cm.items():
   data[key]=dict(confusion=m.tolist(),rows=int(m.sum()),
     macro_f1=float((2*m.diagonal()/np.maximum(1,m.sum(0)+m.sum(1))).mean()),
     visible_correct=int(m[0,0]+m[1,1]),visible_total=int(m[:2].sum()),
     unknown_to_empty=int(m[2,0]),unknown_to_occupied=int(m[2,1]),unknown_total=int(m[2].sum()),
     visible_state_box_joint=joint[key],
     occlusion_subgroups_unknown_truth={k:v.tolist() for k,v in cover[key].items()} if kind=='independent' else None,
     p50_p95_ms=[float(v) for v in np.percentile(time_ms[key],[50,95])])
  result['conditions'][name]=dict(seed_start=start,scenes=count,paired_views=kind=='independent',results=data)
  print(name,{k:(round(v['macro_f1'],4),v['visible_correct'],v['unknown_to_empty'],v['unknown_to_occupied']) for k,v in data.items()},flush=True)
 with a.out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')

if __name__=='__main__':main()
