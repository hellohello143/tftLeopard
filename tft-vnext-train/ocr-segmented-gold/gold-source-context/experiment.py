"""Generated source-context eligibility diagnostic, not actual game OCR."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from sklearn.ensemble import ExtraTreesClassifier
import sklearn

FONTPIN={
 'dejavu/DejaVuSans.ttf':'57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e',
 'dejavu/DejaVuSerif-Bold.ttf':'aac3f559445d23f0f567a243f91f3f6ad6cb4b5cafa1521a3479fffe0637f0bd',
 'liberation/LiberationSans-Regular.ttf':'bade59d822652f76e6941aa87b40a87c13d1cc70db98ededb5011127efafd1d3',
 'liberation/LiberationSerif-Bold.ttf':'443a4dbd694b6e4689925947b456e0532e10b19c90fa32eb39ea6c2cd9db9ebd',
 'noto/NotoSans-Regular.ttf':'89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d',
 'noto/NotoSerif-Bold.ttf':'0af0ff2be8f84910fb21ec5fe1b6b7395e3073250502a334baf6ca2f860c88fe',
 'osifont/osifont.ttf':'1459a7c4143932cec1140ea15e765908be184d07ca34d271320958349c9bc9dd',
}
PARAM=dict(n_estimators=48,max_depth=12,min_samples_leaf=3,n_jobs=1,random_state=182026,class_weight='balanced')
CUT=.90
KINDS=['complete_clean','complete_neighbor','complete_edge','visible_extension','far_extension',
       'frame_hidden_extension','edge_clip','occluded','blank']
P=[.23,.17,.10,.20,.05,.12,.06,.05,.02]

def glyph(font,text):
 b=font.getbbox(text);im=Image.new('L',(b[2]-b[0]+4,b[3]-b[1]+4))
 ImageDraw.Draw(im).text((2-b[0],2-b[1]),text,font=font,fill=255)
 return im.crop(im.getbbox())

def value(rng):
 k=int(rng.integers(1,4));return str(int(rng.integers(0 if k==1 else 10**(k-1),10**k)))

def wing(h):return max(4,round(.6*h))

def prefix(rng,fonts,mode):
 text=value(rng);font=ImageFont.truetype(str(rng.choice(fonts)),44)
 H=int(rng.integers(7 if mode!='normal' else 12,23 if mode!='normal' else 30))
 sq=float(rng.uniform(.5,.90) if mode=='compact' else rng.uniform(.8,1.2))
 pad=int(rng.integers(2,5))
 if mode=='train':
  g=glyph(font,text);w=max(1,round(H*g.width/g.height*sq));mask=np.zeros((H+2*pad,w+2*pad),np.uint8)
  mask[pad:pad+H,pad:pad+w]=np.asarray(g.resize((w,H),Image.Resampling.LANCZOS))
 else:
  gs=[glyph(font,ch) for ch in text];xs=[];rows=[];x=pad
  for g in gs:
   w=max(1,round(H*g.width/g.height*sq*rng.uniform(.93,1.07)))
   rows.append(np.asarray(g.resize((w,H),Image.Resampling.BILINEAR)));xs.append(x)
   x+=w+int(rng.integers(-1,2) if mode=='compact' else rng.integers(1,4))
  width=max(x+pad+1,max(xx+a.shape[1] for xx,a in zip(xs,rows))+pad)
  mask=np.zeros((H+2*pad,width),np.uint8)
  for xx,g in zip(xs,rows):mask[pad:pad+H,xx:xx+g.shape[1]]=np.maximum(mask[pad:pad+H,xx:xx+g.shape[1]],g)
 bg=int(rng.integers(10,65));fg=int(rng.integers(145,245))
 if rng.random()<.2:bg,fg=235-bg,255-fg
 yy,xx=np.mgrid[:mask.shape[0],:mask.shape[1]]
 a=bg+mask.astype(float)/255*(fg-bg)+rng.uniform(-.7,.7)*xx+rng.normal(0,3,mask.shape)
 crop=Image.fromarray(np.uint8(np.clip(a,0,255))).filter(ImageFilter.GaussianBlur(.5 if mode=='compact' else .2))
 g=glyph(font,str(int(rng.integers(0,10))))
 tw=max(2,round(H*g.width/g.height*sq))
 tile=g.resize((tw,H),Image.Resampling.LANCZOS)
 tile=np.asarray(tile,np.float32)/255
 tile=Image.fromarray(np.uint8(np.clip(bg+tile*(fg-bg),0,255)))
 return crop,tile,bg,fg,pad,1/sq,mask

def make(rng,fonts,mode,forced=None):
 crop,tile,bg,fg,pad,asp,mask=prefix(rng,fonts,mode)
 kind=str(rng.choice(KINDS,p=P)) if forced is None else forced
 w,h=crop.size;q=wing(h)
 left=int(rng.integers(q,q*2+5));right=int(rng.integers(q,q*2+7))
 top=int(rng.integers(1,8));bottom=int(rng.integers(1,8))
 # Equal observed geometry distributions for complete edge and hidden extension.
 if kind in ('complete_edge','frame_hidden_extension'):right=int(rng.integers(0,2))
 if kind=='visible_extension':right=max(right,tile.width+4)
 if kind=='far_extension':right=max(right,q+tile.width+6)
 src=Image.new('L',(left+w+right,h+top+bottom),bg)
 src.paste(crop,(left,top));roi=(left,top,left+w,top+h)
 if kind=='visible_extension':
  gap=int(rng.integers(1,4));src.paste(tile,(roi[2]+gap,top+pad))
 elif kind=='far_extension':
  src.paste(tile,(roi[2]+q+3,top+pad))
 elif kind=='frame_hidden_extension':
  longer=Image.new('L',(src.width+tile.width+4,src.height),bg);longer.paste(src,(0,0))
  longer.paste(tile,(src.width+2,top+pad));src=longer.crop((0,0,src.width,src.height))
 elif kind=='complete_neighbor':
  # Unrelated visible glyph/marker; same semantic-neighbor appearance can be ambiguous.
  gap=int(rng.integers(2,max(3,q+2)))
  if rng.random()<.6:
   src.paste(tile,(min(src.width-1,roi[2]+gap),top+pad))
  else:
   x=min(src.width-1,roi[2]+gap)
   ImageDraw.Draw(src).line((x,top+2,x,top+h-3),fill=fg,width=1)
 elif kind=='edge_clip':
  xs=np.flatnonzero((mask>80).any(0))
  candidates=xs[max(0,len(xs)//2):-1]
  end=int(rng.choice(candidates))+1 if len(candidates) else max(2,w//2)
  roi=(left,top,left+end,top+h)
 elif kind=='occluded':
  d=ImageDraw.Draw(src);c=roi[0]+w//2
  d.rectangle((max(roi[0],c-w//5),top,min(roi[2]-1,c+w//4),top+h-1),fill=bg)
 elif kind=='blank':
  ImageDraw.Draw(src).rectangle((roi[0],top,roi[2]-1,top+h-1),fill=bg)
 return src,roi,asp,kind

def normalization(a):
 border=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]])
 inv=bool(np.median(border)>132 and np.quantile(a,.05)<np.median(border)-18)
 z=255-a if inv else a
 lo=float(np.quantile(z,.33));hi=float(np.quantile(z,.995));contrast=hi-lo
 return np.clip((z-lo)/max(contrast,1),0,1),inv,lo,contrast

def cropfeat(src,roi,asp):
 a=np.asarray(src.crop(roi),np.float32)
 n,inv,lo,contrast=normalization(a)
 ys,xs=np.nonzero(n>.39)
 if len(xs):c=n[ys.min():ys.max()+1,xs.min():xs.max()+1];left=int(xs.min());right=int(n.shape[1]-1-xs.max())
 else:c=n;left=right=0
 h,w=c.shape;le,re=float((n[:,0]>.45).mean()),float((n[:,-1]>.45).mean())
 runs=[]
 for t in (.39,.55):
  z=np.any(c>t,axis=0);runs.append(float(np.count_nonzero(z&~np.r_[False,z[:-1]])))
 v=[w*asp/max(h,1),w,h,contrast/255,float(c.mean()),float(c.std()),left,right,le,re,*runs]
 for profile in (c.max(0),c.mean(0)):
  v.extend(np.interp(np.linspace(0,1,24),np.linspace(0,1,w),profile))
 safe=bool(len(xs) and contrast>=22 and left>=1 and right>=1 and le<=.17 and re<=.17)
 return np.asarray(v,np.float32),safe,n,inv,lo,contrast

def contextfeat(src,roi,base):
 f,safe,crop,inv,lo,contrast=base;x0,y0,x1,y1=roi;q=wing(y1-y0)
 a=np.asarray(src,np.float32)
 left=a[y0:y1,max(0,x0-q):x0][:,::-1];right=a[y0:y1,x1:min(src.width,x1+q)]
 result=[];support=[]
 rowink=(crop>.39).any(1)
 for band in (left,right):
  w=band.shape[1]
  if not w:
   result.extend([0.]*24);support.append((0,0.0));continue
  z=np.clip(((255-band if inv else band)-lo)/max(contrast,1),0,1)
  ink=z>.39;cols=ink.any(0);rs=ink.any(1);hits=np.flatnonzero(cols)
  near=z[:,:max(1,w//2)];far=z[:,w//2:]
  first=(float(hits.min())/q if len(hits) else 1.)
  v=[w/q,float(z.mean()),float(z.std()),float(z.max()),float(ink.mean()),float((z>.55).mean()),
     float((near>.39).mean()),float((far>.39).mean()),float((rs&rowink).mean()),
     float(z.max(0).mean()),first,float(np.count_nonzero(cols&~np.r_[False,cols[:-1]]))]
  for profile in (z.max(0),z.mean(0)):
   v.extend(np.interp(np.linspace(0,1,6),np.linspace(0,1,w),profile))
  result.extend(v);support.append((w,float(ink.mean())))
 assert len(f)==60 and len(result)==48
 # Source-envelope is a finite visible-band rule, NOT actual full-token field verification.
 envelope=bool(safe and all(w>=q and frac<=.02 for w,frac in support))
 return np.concatenate([f,np.asarray(result,np.float32)]),envelope

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args()
 if a.out.exists():raise ValueError('refuse overwrite')
 fonts=[str(Path('/usr/share/fonts/truetype')/x) for x in FONTPIN]
 for path,sha in zip(fonts,FONTPIN.values()):
  if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=sha:raise ValueError('font differs from pin '+path)
 rng=np.random.default_rng(1821100);X=[];y=[];kinds={}
 for _ in range(5000):
  src,roi,asp,kind=make(rng,fonts[:4],'train')
  f,_=contextfeat(src,roi,cropfeat(src,roi,asp));X.append(f);y.append(int(kind.startswith('complete')))
  kinds[kind]=kinds.get(kind,0)+1
 X=np.stack(X);y=np.asarray(y)
 heads={key:ExtraTreesClassifier(**PARAM).fit(X[:,:d],y) for key,d in [('crop_head',60),('context_head',108)]}
 assert all(m.classes_.tolist()==[0,1] for m in heads.values())
 print('trained',len(y),kinds,flush=True)

 def predict(src,roi,asp):
  start=time.perf_counter_ns();b=cropfeat(src,roi,asp)
  cropms=(time.perf_counter_ns()-start)/1e6;start=time.perf_counter_ns()
  f,envelope=contextfeat(src,roi,b);ctxms=cropms+(time.perf_counter_ns()-start)/1e6
  scores={'crop_rule':float(b[1]),'envelope_rule':float(envelope)}
  times={'crop_rule':cropms,'envelope_rule':ctxms}
  for k,dim,base in [('crop_head',60,cropms),('context_head',108,ctxms)]:
   start=time.perf_counter_ns();scores[k]=float(heads[k].predict_proba(f[None,:dim])[0,1])
   times[k]=base+(time.perf_counter_ns()-start)/1e6
  votes={k:q >= (CUT if k.endswith('head') else .5) for k,q in scores.items()}
  return votes,times,scores
 def suite(n,seed,mode):
  rng=np.random.default_rng(seed);rows={k:{'kinds':{},'times':[]} for k in ('crop_rule','envelope_rule','crop_head','context_head')}
  for _ in range(n):
   src,roi,asp,kind=make(rng,fonts[:4] if mode=='train' else fonts[4:],mode)
   votes,times,scores=predict(src,roi,asp)
   for k,v in votes.items():
    c=rows[k]['kinds'].setdefault(kind,{'total':0,'accepted':0});c['total']+=1;c['accepted']+=int(v)
    rows[k]['times'].append(times[k])
  for r in rows.values():
   c=r['kinds']; r['complete_covered']=sum(s['accepted'] for k,s in c.items() if k.startswith('complete'))
   r['complete_total']=sum(s['total'] for k,s in c.items() if k.startswith('complete'))
   r['complete_abstain']=r['complete_total']-r['complete_covered']
   r['incomplete_false']=sum(s['accepted'] for k,s in c.items() if not k.startswith('complete'))
   r['incomplete_total']=sum(s['total'] for k,s in c.items() if not k.startswith('complete'))
   r['p50_p95_ms']=np.percentile(r.pop('times'),[50,95]).tolist()
  return rows
 res=dict(scope='generated source context only; no actual game completeness/accuracy; original OCR default unchanged/unrun',
          font_pin=FONTPIN,train={'rows':5000,'kinds':kinds,'settings':PARAM,'cutoff':CUT,'features':[60,108],
                                'numpy':np.__version__,'sklearn':sklearn.__version__},
          calibration_diagnostic_only=suite(600,1822200,'train'),holdout={})
 for mode,seed in [('normal',1823300),('compact',1824400)]:
  res['holdout'][mode]=suite(800,seed,mode)
  print(mode,{k:(v['complete_covered'],v['complete_total'],v['incomplete_false'],v['incomplete_total']) for k,v in res['holdout'][mode].items()},flush=True)
 rng=np.random.default_rng(1825500);n=160;keys=('crop_rule','envelope_rule','crop_head','context_head')
 wide={k:dict(complete_accept=0,visible_extension_false=0,equal_decision=0,equal_score=0,
              correct_accept_reject_pair=0) for k in keys}
 edge={k:dict(complete_accept=0,hidden_extension_false=0,equal_decision=0,equal_score=0) for k in keys}
 hashes=set()
 for i in range(n):
  crop,tile,bg,fg,pad,asp,mask=prefix(rng,fonts[4:],'normal')
  w,h=crop.size;q=wing(h);left=q+3;top=3
  A=Image.new('L',(left+w+max(2*q+3,tile.width+4),h+6),bg);A.paste(crop,(left,top))
  roi=(left,top,left+w,top+h)
  B=A.copy();B.paste(tile,(roi[2]+1,top+pad))
  # D is the captured prefix of conceptual source B ending before visible extension.
  C=A.crop((0,0,roi[2],A.height));D=B.crop((0,0,roi[2],B.height))
  chunks=[s.crop(roi).tobytes() for s in (A,B,C,D)]
  assert all(c==chunks[0] for c in chunks) and A.tobytes()!=B.tobytes() and C.tobytes()==D.tobytes()
  assert hashlib.sha256(C.tobytes()).digest()==hashlib.sha256(D.tobytes()).digest()
  hashes.add(hashlib.sha256(chunks[0]).hexdigest())
  va,_,qa=predict(A,roi,asp);vb,_,qb=predict(B,roi,asp);vc,_,qc=predict(C,roi,asp);vd,_,qd=predict(D,roi,asp)
  for k in keys:
   wide[k]['complete_accept']+=int(va[k]);wide[k]['visible_extension_false']+=int(vb[k])
   wide[k]['equal_decision']+=int(va[k]==vb[k]);wide[k]['equal_score']+=int(qa[k]==qb[k]);wide[k]['correct_accept_reject_pair']+=int(va[k] and not vb[k])
   edge[k]['complete_accept']+=int(vc[k]);edge[k]['hidden_extension_false']+=int(vd[k])
   edge[k]['equal_decision']+=int(vc[k]==vd[k]);edge[k]['equal_score']+=int(qc[k]==qd[k])
 res['quartets']={'groups':n,'same_crop_bytes_groups':n,'distinct_crop_hashes':len(hashes),
                   'wide_source_diff_groups':n,'frame_edge_source_identical_groups':n,
                   'wide_actual_context':wide,'frame_edge_same_captured_canvas':edge}
 print('quartets',res['quartets'],flush=True)
 with a.out.open('x') as f:json.dump(res,f,indent=2,allow_nan=False);f.write('\n')

if __name__=='__main__':main()
