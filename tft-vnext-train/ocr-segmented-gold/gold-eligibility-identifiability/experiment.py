"""Generated whole-token visibility and exact image-equivalence proof."""
import argparse,hashlib,json,time,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from sklearn.ensemble import ExtraTreesClassifier
import sklearn
from scipy.special import softmax

PIN={
 'ocr-segmented-gold/segmented_gold.py':'925eb7997947e2e8a0113eccf3dd5c69b3525684bb9f961aa8e91b07f974ec1c',
 'ocr-segmented-gold/segmented_predictor.py':'0f9a9ddd5efca8ac35f9103f85a354219496f81c150c8eaa1779024eb5e9f5b5',
 'ocr-segmented-gold/segmented-gold-weights.npz':'f78fb1a8d518e61e388fc10d0a5e138b42a09803ccab4304a5b36d06128d2e0c',
 'ocr-expanded-grammar/expanded_data.py':'58b97f82a007b9765f5115c75a5680cf212617f5f2184eb5afca2b7105cee0f8',
 'ocr-level-closedset/train_level.py':'4082d613a9a0cec4779dc91ac321578f63ab7f8e1670bd0fe6ca49ef8320e18b',
 'ocr-resolution-robust/train_resolution.py':'8174b26d987534591fbb53b72b708e06d88d80f3605cf66db8d34fcc5714a5fe',
 'sequence-ocr/train_ocr.py':'db9937d1d0f9dbb9875dc26b1b0bf55dc66121300ed8e663211f2e23fecf05e3',
 'sequence-ocr/tiny_variant.py':'d4352402dbcc277e9aca905ce1fce72617aa12b22004c9619c55261db0557f15',
 'sequence-ocr/gold_specialist.py':'810881fdb7b16ad627fbabab841e48dcdd6c508491bde7bf13970097c0c69629',
}
FONTPIN={
 'dejavu/DejaVuSans.ttf':'57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e',
 'dejavu/DejaVuSerif-Bold.ttf':'aac3f559445d23f0f567a243f91f3f6ad6cb4b5cafa1521a3479fffe0637f0bd',
 'liberation/LiberationSans-Regular.ttf':'bade59d822652f76e6941aa87b40a87c13d1cc70db98ededb5011127efafd1d3',
 'liberation/LiberationSerif-Bold.ttf':'443a4dbd694b6e4689925947b456e0532e10b19c90fa32eb39ea6c2cd9db9ebd',
 'noto/NotoSans-Regular.ttf':'89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d',
 'noto/NotoSerif-Bold.ttf':'0af0ff2be8f84910fb21ec5fe1b6b7395e3073250502a334baf6ca2f860c88fe',
 'osifont/osifont.ttf':'1459a7c4143932cec1140ea15e765908be184d07ca34d271320958349c9bc9dd',
}
PARAM=dict(n_estimators=48,max_depth=12,min_samples_leaf=3,n_jobs=1,random_state=181026,class_weight='balanced')
CUT=.90

def glyph(font,text):
 b=font.getbbox(text); im=Image.new('L',(b[2]-b[0]+6,b[3]-b[1]+6))
 ImageDraw.Draw(im).text((3-b[0],3-b[1]),text,font=font,fill=255)
 return im.crop(im.getbbox())

def value(rng,k=None):
 k=int(rng.integers(1,5)) if k is None else k
 return str(int(rng.integers(0 if k==1 else 10**(k-1),10**k)))

def construction(rng,fonts,mode,force=None,forced_text=None):
 # Pixels built from original licensed font glyphs; labels come only from known generator operation.
 s=forced_text if forced_text is not None else value(rng)
 kind=str(rng.choice(['complete','edge_clip','occlusion','no_token'],p=[.5,.25,.15,.10])) if force is None else force
 font=ImageFont.truetype(str(rng.choice(fonts)),48)
 H=int(rng.integers(7 if mode!='normal' else 12,24 if mode!='normal' else 29))
 squeeze=float(rng.uniform(.48,.92) if mode=='compact' else rng.uniform(.76,1.22))
 pad=int(rng.integers(1,5))
 if mode=='original':
  g=glyph(font,s)
  W=max(1,round(H*g.width/g.height*squeeze))
  mask=np.zeros((H+pad*2,W+pad*2),np.uint8)
  mask[pad:pad+H,pad:pad+W]=np.asarray(g.resize((W,H),Image.Resampling.LANCZOS))
 else:
  # Independent glyph positioning, fractional width and native uneven tracking.
  gs=[glyph(font,ch) for ch in s];xs=[];rows=[];x=pad
  for g in gs:
   w=max(1,round(H*g.width/g.height*squeeze*rng.uniform(.92,1.08)))
   rows.append(np.asarray(g.resize((w,H),Image.Resampling.BILINEAR)));xs.append(x)
   x+=w+int(rng.integers(-1,2) if mode=='compact' else rng.integers(1,4))
  width=max(x+pad+2,max(xx+a.shape[1] for xx,a in zip(xs,rows))+pad)
  mask=np.zeros((H+2*pad,width),np.uint8)
  for xx,g in zip(xs,rows):mask[pad:pad+H,xx:xx+g.shape[1]]=np.maximum(mask[pad:pad+H,xx:xx+g.shape[1]],g)
 bg=int(rng.integers(12,68));fg=int(rng.integers(135,246))
 if rng.random()<.20:bg,fg=235-bg,255-fg
 yy,xx=np.mgrid[:mask.shape[0],:mask.shape[1]]
 v=bg+mask.astype(float)/255*(fg-bg)+rng.uniform(-.8,.8)*xx+rng.normal(0,4 if mode=='compact' else 2,mask.shape)
 im=Image.fromarray(np.uint8(np.clip(v,0,255)))
 if kind=='edge_clip':
  # Select a cut intersecting known final visible glyph support, not synthetic label leakage.
  channels=np.flatnonzero((mask>80).any(0)); candidates=channels[max(0,len(channels)//2):-1]
  cut=int(rng.choice(candidates))+1 if len(candidates) else max(2,im.width//2)
  im=im.crop((0,0,cut,im.height))
 elif kind=='occlusion':
  d=ImageDraw.Draw(im); pivot=im.width//2
  d.rectangle((max(0,pivot-im.width//5),0,min(im.width-1,pivot+im.width//4),im.height-1),fill=bg)
 elif kind=='no_token':
  d=ImageDraw.Draw(im);d.rectangle((0,0,im.width-1,im.height-1),fill=bg)
  if rng.random()<.4:d.line((0,im.height//2,im.width-1,im.height//2),fill=int((bg+fg)/2),width=1)
 im=im.filter(ImageFilter.GaussianBlur(.55 if mode=='compact' else .23))
 return im,1/squeeze,s,kind

def features(im,aspect):
 a=np.asarray(im.convert('L'),np.float32)
 if min(a.shape)<2:return np.zeros(60,np.float32),False
 border=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]])
 if np.median(border)>132 and np.quantile(a,.05)<np.median(border)-18:a=255-a
 lo=float(np.quantile(a,.33));hi=float(np.quantile(a,.995));contrast=hi-lo;n=np.clip((a-lo)/max(contrast,1),0,1)
 ys,xs=np.nonzero(n>.39)
 if len(xs):
  c=n[ys.min():ys.max()+1,xs.min():xs.max()+1]
  left,right=int(xs.min()),int(n.shape[1]-1-xs.max())
 else:c=n;left=right=0
 h,w=c.shape
 runs=[]
 for t in (.39,.55):
  z=np.any(c>t,axis=0);runs.append(float(np.count_nonzero(z&~np.r_[False,z[:-1]])))
 le,re=float((n[:,0]>.45).mean()),float((n[:,-1]>.45).mean())
 v=[w*aspect/max(1,h),w,h,contrast/255,float(c.mean()),float(c.std()),left,right,le,re,*runs]
 for profile in [c.max(0),c.mean(0)]:
  v.extend(np.interp(np.linspace(0,1,24),np.linspace(0,1,w),profile))
 assert len(v)==60
 safe=bool(len(xs) and contrast>=22 and left>=1 and right>=1 and le<=.17 and re<=.17)
 return np.asarray(v,np.float32),safe

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--train-root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args()
 if a.out.exists():raise ValueError('refuse overwrite')
 for name,sha in PIN.items():
  if hashlib.sha256((a.train_root/name).read_bytes()).hexdigest()!=sha:raise ValueError('dependency mismatch '+name)
 fonts=[str(Path('/usr/share/fonts/truetype')/x) for x in FONTPIN]
 for path,sha in zip(fonts,FONTPIN.values()):
  if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=sha:raise ValueError('font mismatch '+path)
 sys.path.insert(0,str((a.train_root/'ocr-segmented-gold').resolve()))
 import segmented_gold as sg
 from segmented_predictor import load
 frozen,temp,th,st,mx,my=load();assert th==st==1.01
 rng=np.random.default_rng(1811100);x=[];y=[];kinds={}
 for _ in range(5000):
  im,asp,s,kind=construction(rng,fonts[:4],'original')
  x.append(features(im,asp)[0]);y.append(int(kind=='complete'));kinds[kind]=kinds.get(kind,0)+1
 x=np.stack(x);y=np.asarray(y)
 heads={k:ExtraTreesClassifier(**PARAM).fit(x[:,:dim],y) for k,dim in [('edge_head',12),('profile_head',60)]}
 assert all(m.classes_.tolist()==[0,1] for m in heads.values())
 print('trained',len(y),kinds,flush=True)

 def predict(im,asp):
  # Measure full pixel feature extraction and one separate head's score per arm.
  start=time.perf_counter_ns();f,safe=features(im,asp);elapsed=(time.perf_counter_ns()-start)/1e6
  votes={'edge_rule':safe};times={'edge_rule':elapsed};scores={'edge_rule':float(safe)}
  for key,dim in [('edge_head',12),('profile_head',60)]:
   start=time.perf_counter_ns();q=float(heads[key].predict_proba(f[None,:dim])[0,1])
   times[key]=elapsed+(time.perf_counter_ns()-start)/1e6;scores[key]=q;votes[key]=q>=CUT
  return votes,times,scores
 def raw_ocr(im,asp):
  vec,reason=sg.segment(im,asp)
  if reason!='segmented':return None
  q=softmax(sg.lv.forward(vec,frozen)[0]/temp,axis=1);s=''.join(sg.CLASSES[i] for i in q.argmax(1))
  return s if sg.grammar(s) else None

 def suite(n,seed,mode):
  rng=np.random.default_rng(seed)
  stats={k:{'kinds':{},'times':[]} for k in ('edge_rule','edge_head','profile_head')}
  raw={'exact_complete':0,'wrong_complete':0,'abstain_complete':0,'incomplete_false':0}
  for _ in range(n):
   im,asp,s,kind=construction(rng,fonts[:4] if mode=='original' else fonts[4:],mode)
   votes,times,scores=predict(im,asp)
   for key,eligible in votes.items():
    c=stats[key]['kinds'].setdefault(kind,{'accepted':0,'total':0})
    c['accepted']+=int(eligible);c['total']+=1;stats[key]['times'].append(times[key])
   v=raw_ocr(im,asp)
   if kind=='complete':
    raw['exact_complete']+=int(v==s);raw['wrong_complete']+=int(v is not None and v!=s);raw['abstain_complete']+=int(v is None)
   else:raw['incomplete_false']+=int(v is not None)
  for v in stats.values():
   v['complete_covered']=v['kinds']['complete']['accepted'];v['complete_total']=v['kinds']['complete']['total']
   v['complete_abstained']=v['complete_total']-v['complete_covered']
   v['incomplete_false']=sum(c['accepted'] for k,c in v['kinds'].items() if k!='complete')
   v['incomplete_total']=sum(c['total'] for k,c in v['kinds'].items() if k!='complete')
   v['p50_p95_ms']=np.percentile(v.pop('times'),[50,95]).tolist()
  return {'cases':n,'eligibility':stats,'frozen_raw_ocr_not_accepted':raw,
          'actual_frozen_default_accepted':0}
 result={'scope':'generated only, no actual TFT visibility/accuracy/identity',
         'pin':PIN,'font_pin':FONTPIN,'train':{'rows':5000,'kinds':kinds,'tree_settings':PARAM,
                                           'feature_counts':[12,60],'fixed_cutoff':CUT,
                                           'numpy':np.__version__,'sklearn':sklearn.__version__},
         'calibration_diagnostic_only':suite(600,1812200,'original'),
         'holdout':{}}
 for mode,seed in [('normal',1813300),('compact',1814400)]:
  result['holdout'][mode]=suite(800,seed,mode)
  print(mode,{k:(v['complete_covered'],v['complete_total'],v['incomplete_false'],v['incomplete_total']) for k,v in result['holdout'][mode]['eligibility'].items()},flush=True)
 # Every pair is explicitly derived from two source constructions and SAME crop bytes.
 rng=np.random.default_rng(1815500);n=240;hashes=set()
 pair={k:dict(complete_accept=0,incomplete_false=0,equal_decision=0,equal_score=0)
       for k in ('edge_rule','edge_head','profile_head')}
 pair_raw={'complete_exact':0,'complete_wrong':0,'incomplete_false':0,'equal_raw_literal':0}
 for i in range(n):
  s=value(rng,int(rng.integers(1,4)))
  short,asp,_,_=construction(rng,fonts[4:],'normal',force='complete',forced_text=s)
  extension=str(int(rng.integers(0,10)))
  g=glyph(ImageFont.truetype(fonts[4],30),extension)
  # Genuine longer source canvas: append real generated digit beyond visible extent,
  # leaving original prefix and padded crop untouched. No digit passed to either predictor.
  tile=g.resize((max(2,short.height//3),max(2,short.height//2)),Image.Resampling.BILINEAR)
  long=Image.new('L',(short.width+tile.width+2,short.height),20)
  long.paste(short,(0,0));long.paste(tile,(short.width+1,(short.height-tile.height)//2))
  clipped=long.crop((0,0,short.width,short.height))
  h1=hashlib.sha256(short.tobytes()).hexdigest();h2=hashlib.sha256(clipped.tobytes()).hexdigest()
  assert h1==h2 and short.tobytes()==clipped.tobytes() and long.width>short.width
  assert long.crop((short.width+1,0,long.width,long.height)).getextrema()[1]>100
  hashes.add(h1)
  va,_,qa=predict(short,asp);vb,_,qb=predict(clipped,asp)
  for k in pair:
   pair[k]['complete_accept']+=int(va[k]);pair[k]['incomplete_false']+=int(vb[k])
   pair[k]['equal_decision']+=int(va[k]==vb[k]);pair[k]['equal_score']+=int(qa[k]==qb[k])
  ra=raw_ocr(short,asp);rb=raw_ocr(clipped,asp)
  pair_raw['complete_exact']+=int(ra==s);pair_raw['complete_wrong']+=int(ra is not None and ra!=s)
  pair_raw['incomplete_false']+=int(rb is not None);pair_raw['equal_raw_literal']+=int(ra==rb)
 result['equivalence']={'pairs':n,'sha_equal_pairs':n,'distinct_crop_hashes':len(hashes),
                         'identical_aspect_and_unknown_source_extent':True,'eligibility':pair,
                         'frozen_raw_ocr_not_accepted':pair_raw,'actual_frozen_default_accepted':0,
                         'external_full_extent_unknown_policy':{'complete_accept':0,'incomplete_false':0,'abstained':n*2}}
 print('equivalence',result['equivalence'],flush=True)
 with a.out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')

if __name__=='__main__':main()
