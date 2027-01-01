"""Generated count-constrained gold token segmentation experiment, no game assets."""
import argparse,hashlib,io,json,time,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from sklearn.ensemble import ExtraTreesClassifier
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
PARAM=dict(n_estimators=48,max_depth=12,min_samples_leaf=3,n_jobs=2,random_state=170026,class_weight='balanced')
GRID=[.6,.7,.8,.9,.95,1.01]
BAD=['','x','I','12-3','1.23','-27','1,23','01','0001','10,000','12345','12:4','8h','2,']

def sample_text(rng):
 n=int(rng.integers(1,5))
 num=int(rng.integers(0 if n==1 else 10**(n-1),10**n));s=str(num)
 if n==4 and rng.random()<.5:s=s[0]+','+s[1:]
 truth=s; corrupt=False
 if rng.random()<.28:
  truth=None
  if rng.random()<.35:corrupt=True
  else:s=str(rng.choice(BAD))
 return s,truth,corrupt

def independent(rng,fonts,compact):
 s,truth,corrupt=sample_text(rng)
 font=ImageFont.truetype(str(rng.choice(fonts)),42)
 # Separate native character positions, independent renderer from original string draw.
 units=[]
 for ch in s:
  bounds=font.getbbox(ch);g=Image.new('L',(bounds[2]-bounds[0]+4,bounds[3]-bounds[1]+4))
  ImageDraw.Draw(g).text((2-bounds[0],2-bounds[1]),ch,font=font,fill=255)
  if g.getbbox():units.append((ch,g.crop(g.getbbox())))
 height=int(rng.integers(8 if compact else 12,23 if compact else 31))
 squeeze=float(rng.uniform(.58,.9) if compact else rng.uniform(.9,1.2))
 pad=int(rng.integers(2,5));xs=[];gm=[];x=pad
 for ch,g in units:
  h=max(2,round(height*(.32 if ch==',' else 1)))
  w=max(1,round(h*g.width/g.height*squeeze))
  gm.append(g.resize((w,h),Image.Resampling.LANCZOS))
  xs.append(x)
  x+=w+int(rng.integers(-1,2) if compact else rng.integers(1,4))
 W=max(pad*2+3,x+pad+1);H=height+2*pad+4
 mask=np.zeros((H,W),np.uint8)
 for at,g in zip(xs,gm):
  ar=np.asarray(g);y=pad+height-ar.shape[0]+int(rng.integers(-1,2))
  mask[y:y+ar.shape[0],at:at+ar.shape[1]]=np.maximum(mask[y:y+ar.shape[0],at:at+ar.shape[1]],ar)
 bg=int(rng.integers(12,67));fg=int(rng.integers(145,242))
 if rng.random()<.25:bg,fg=220-bg,255-fg
 yy,xx=np.mgrid[:H,:W]
 data=bg+mask.astype(float)/255*(fg-bg)+rng.uniform(-1.0,1.0)*xx+rng.normal(0,4 if compact else 2,(H,W))
 im=Image.fromarray(np.clip(data,0,255).astype(np.uint8))
 if corrupt:
  if rng.random()<.5:im=im.crop((min(W-2,pad+2),0,W,H))
  else:ImageDraw.Draw(im).rectangle((0,0,max(2,W//3),H-1),fill=bg)
 im=im.filter(ImageFilter.GaussianBlur(.65 if compact else .25))
 bio=io.BytesIO();im.save(bio,'JPEG',quality=45 if compact else 82);bio.seek(0)
 return Image.open(bio).copy(),1/squeeze,truth

def normalize(im):
 a=np.asarray(im.convert('L'),np.float32)
 if min(a.shape)<3:return None,None
 b=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]])
 if np.median(b)>132 and np.quantile(a,.05)<np.median(b)-18:a=255-a
 lo=float(np.quantile(a,.33));hi=float(np.quantile(a,.995));c=hi-lo
 return np.clip((a-lo)/max(c,1),0,1),c

def feat(im,aspect):
 n,c=normalize(im)
 if n is None:return np.zeros(80,np.float32)
 ys,xs=np.nonzero(n>.39)
 if len(xs):a=n[ys.min():ys.max()+1,xs.min():xs.max()+1]
 else:a=n
 h,w=a.shape
 runs=[]
 for t in (.25,.39,.55,.7):
  col=np.any(a>t,axis=0);runs.append(float(np.count_nonzero(col&~np.r_[False,col[:-1]])))
 f=[w*aspect/max(h,1),w,h,c/255,float(a.mean()),float(a.std()),*runs,
    float((n[:,0]>.45).mean()),float((n[:,-1]>.45).mean())]
 # 12 basic stats + 68 projection samples.
 u=np.linspace(0,1,w)
 for v,d in ((a.max(0),24),(a.mean(0),24),((a>.5).mean(0),20)):
  f.extend(np.interp(np.linspace(0,1,d),u,v))
 assert len(f)==80
 return np.asarray(f,np.float32)

def split(im,asp,k):
 n,c=normalize(im)
 if n is None or c<22 or k<2 or k>5:return None
 if max((n[:,0]>.45).mean(),(n[:,-1]>.45).mean())>.17:return None
 ys,xs=np.nonzero(n>.39)
 if not len(xs):return None
 top,bottom=int(ys.min()),int(ys.max())+1;l,r=int(xs.min()),int(xs.max())+1
 a=n[:,l:r];W=r-l;full_h=bottom-top
 if full_h<5 or W<k or W>160:return None
 avg=W/k;minimum=max(1,int(avg*.24));maximum=max(minimum,int(np.ceil(avg*2.2)))
 ink=a[top:bottom]
 # Low projection valley preferred; no equal-width forced split.
 v=.6*ink.max(0)+.4*ink.mean(0)
 cutcost=np.r_[0,np.minimum(v[:-1],v[1:]),0]
 dp=np.full((k+1,W+1),np.inf); prev=np.full((k+1,W+1),-1,int); dp[0,0]=0
 for t in range(1,k+1):
  for end in range(1,W+1):
   q=np.arange(max(0,end-maximum),end-minimum+1)
   if not len(q):continue
   # Penalize cuts through ink and unusually sized spans; permit narrow comma.
   cost=dp[t-1,q]+cutcost[end]+.12*((end-q)/avg-1)**2
   j=int(np.argmin(cost));dp[t,end]=cost[j];prev[t,end]=q[j]
 if not np.isfinite(dp[k,W]):return None
 end=W; boundaries=[W]
 for t in range(k,0,-1):
  end=int(prev[t,end]);boundaries.append(end)
 boundaries=boundaries[::-1]
 if boundaries[0]!=0 or any(cutcost[b]>.7 for b in boundaries[1:-1]):return None
 fs=[]
 for l0,r0 in zip(boundaries,boundaries[1:]):
  z=a[:,l0:r0]; yy,xx=np.nonzero(z>.39)
  if not len(yy):return None
  y1,y2=int(yy.min()),int(yy.max())+1;g=z[y1:y2];h,w=g.shape
  v1=Image.fromarray(np.uint8(g*255)).resize((18,18),Image.Resampling.BILINEAR)
  v2=Image.fromarray(np.uint8((g>.45)*255)).resize((18,18),Image.Resampling.BILINEAR)
  geom=np.array([min(w*asp/max(1,h),3)/2,min(h,45)/30,h/full_h,(y1-top)/full_h,(y2-top)/full_h,c/255],np.float32)
  fs.append(np.concatenate([np.asarray(v1,np.float32).ravel()/255,np.asarray(v2,np.float32).ravel()/255,geom]))
 return np.stack(fs)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--train-root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args()
 if a.out.exists():raise ValueError('refuse overwrite')
 for name,sha in PIN.items():
  if hashlib.sha256((a.train_root/name).read_bytes()).hexdigest()!=sha:raise ValueError('code/weight pin mismatch '+name)
 fonts=[str(Path('/usr/share/fonts/truetype')/x) for x in FONTPIN]
 for path,sha in zip(fonts,FONTPIN.values()):
  if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=sha:raise ValueError('font pin mismatch '+path)
 sys.path.insert(0,str((a.train_root/'ocr-segmented-gold').resolve()))
 import segmented_gold as sg
 from segmented_predictor import load
 model,temp,old,strict,mx,my=load()
 assert old==1.01 and strict==1.01
 def make_old(rng,stress):
  s,t,corrupt=sample_text(rng)
  im,asp,_=sg.render(rng,fonts[:4],s,t is None,corrupt,stress)
  return im,asp,t
 rng=np.random.default_rng(1701100);X=[];Y=[]
 for _ in range(5000):
  im,asp,t=make_old(rng,False);X.append(feat(im,asp));Y.append(0 if t is None else len(t))
 X=np.stack(X);Y=np.asarray(Y)
 fits={}
 for key,n in [('small',12),('profile',80)]:
  fits[key]=ExtraTreesClassifier(**PARAM).fit(X[:,:n],Y)
  assert fits[key].classes_.tolist()==list(range(6))
 print('trained',len(Y),np.bincount(Y).tolist(),flush=True)

 def decode_vec(vec):
  if vec is None:return None,0.
  q=softmax(sg.lv.forward(vec,model)[0]/temp,axis=1);ii=q.argmax(1)
  s=''.join(sg.CLASSES[i] for i in ii)
  return (s,float(np.prod(q[np.arange(len(ii)),ii]))) if sg.grammar(s) else (None,0.)
 def baseline(im,asp):
  x,r=sg.segment(im,asp)
  label,score=decode_vec(x if r=='segmented' else None)
  return label,score,r
 def candidate(im,asp,r,model,n):
  f=feat(im,asp)[:n];q=model.predict_proba(f[None,:])[0];k=int(q.argmax());score=float(q[k])
  if r!='unstable_segmentation' or k<2:return None,0.,k,score
  label,glyph=decode_vec(split(im,asp,k))
  return label,glyph,k,score

 def collect(n,seed,mode):
  rng=np.random.default_rng(seed);res=[]
  for i in range(n):
   im,asp,t=make_old(rng,True) if mode=='cal' else independent(rng,fonts[4:],mode=='compact')
   st=time.perf_counter_ns();b,bs,reason=baseline(im,asp);base_ms=(time.perf_counter_ns()-st)/1e6
   row={'t':t,'b':b,'reason':reason,'base_ms':base_ms}
   for key,nf in [('small',12),('profile',80)]:
    st=time.perf_counter_ns();label,glyph,k,score=candidate(im,asp,reason,fits[key],nf)
    elapsed=(time.perf_counter_ns()-st)/1e6
    row[key]=(label,glyph,k,score,elapsed)
   res.append(row)
  return res
 def eligible(c,t):
  label,glyph,k,score,_=c
  return label is not None and glyph>=.8 and score>=t
 def metric(values,truths):
  correct=wrong=neg=short=0;visible=sum(t is not None for t in truths);negative=len(truths)-visible
  for v,t in zip(values,truths):
   if v is None:continue
   if t is None:neg+=1
   elif v==t:correct+=1
   else:
    wrong+=1;short+=int(len(t.replace(',',''))==4 and len(v.replace(',',''))<4)
  return dict(exact=correct,wrong_visible=wrong,negative_false=neg,short_four=short,visible=visible,negative=negative)
 cal=collect(1200,1702200,'cal')
 chosen={}
 for key in fits:
  options=[]
  for th in GRID:
   m=metric([r[key][0] if eligible(r[key],th) else None for r in cal],[r['t'] for r in cal])
   if m['exact']>=30 and m['wrong_visible']==m['negative_false']==0:options.append((m['exact'],th,m))
  chosen[key]=max(options,key=lambda x:x[:2])[1] if options else 1.01
 print('frozen calibration thresholds',chosen,flush=True)
 def summary(rows):
  tr=[r['t'] for r in rows];b=[r['b'] for r in rows]
  report={'raw_projection':metric(b,tr),'unstable':sum(r['reason']=='unstable_segmentation' for r in rows),
          'frozen_default':metric([None]*len(rows),tr),'projection_p50_p95_ms':np.percentile([r['base_ms'] for r in rows],[50,95]).tolist()}
  for key in fits:
   # Exploratory raw rescue requires glyph floor only; no learned count score floor.
   res=[r[key][0] if r[key][1]>=.8 else None for r in rows]
   accepted=[r[key][0] if eligible(r[key],chosen[key]) else None for r in rows]
   report[key]={'count_exact':int(sum(r[key][2]==(0 if r['t'] is None else len(r['t'])) for r in rows)),
                'raw_rescue_only':metric(res,tr),'raw_projection_plus_rescue':metric([x if x is not None else y for x,y in zip(b,res)],tr),
                'calibrated_rescue_only':metric(accepted,tr),'chosen_count_threshold':chosen[key],
                'candidate_pipeline_p50_p95_ms':np.percentile([r['base_ms']+(r[key][-1] if r['reason']=='unstable_segmentation' else 0) for r in rows],[50,95]).tolist()}
  return report
 out=dict(scope='original generated only, no actual visual data',pin=PIN,font_pin=FONTPIN,
          train={'rows':len(Y),'class_counts':np.bincount(Y).tolist(),'params':PARAM,'feature_counts':[12,80]},
          calibration=summary(cal),holdout={})
 for mode,seed in [('normal',1703300),('compact',1704400)]:
  r=collect(800,seed,mode); out['holdout'][mode]=summary(r);print(mode,out['holdout'][mode],flush=True)
 with a.out.open('x') as f:json.dump(out,f,indent=2,allow_nan=False);f.write('\n')

if __name__=='__main__':main()
