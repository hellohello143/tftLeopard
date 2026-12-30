"""Independent procedurally generated layout-aware calibration of learned tiny-heavy + frozen PP-OCRv6.
Two model predictions, all policies declared before synthetic test. Historical outputs scored only after selection.
"""
import os,sys,pathlib,hashlib,json,io,re,collections
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'sequence-ocr'))
from tiny_predictor import predict_crop as tiny
from probe import Reader,candidate,accept
FIELDS=('phase.round_raw','lobby.level','economy.gold')
POLICIES=('tiny','pp90','union','agreement')
CF=['/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf']
TF=['/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf','/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf','/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf']
def render_text(font,text,width,height):
 f=ImageFont.truetype(font,48)
 if not text:return Image.new('L',(1,1))
 b=f.getbbox(text);im=Image.new('L',(max(1,b[2]-b[0]),max(1,b[3]-b[1])))
 ImageDraw.Draw(im).text((-b[0],-b[1]),text,font=f,fill=255)
 return im.resize((max(1,min(width,round(height*im.width/im.height))),max(1,height)),Image.Resampling.LANCZOS)
def synthetic(rng,field,fonts):
 neg=rng.random()<.22
 if field=='phase.round_raw':
  truth=f'{rng.integers(1,10)}-{rng.integers(1,10)}';txt=truth;w,h=26,19;box=(4,1,21,14)
  if neg:txt=rng.choice(['','?','23','2/3','x-x','1:1','--'])
 elif field=='lobby.level':
  truth=int(rng.integers(1,11));txt=str(truth);w,h=35,19;box=(15,6,30,19)
  if neg:txt=rng.choice(['','?','-','x','11'])
 else:
  truth=int(rng.integers(0,160));txt=str(truth);w,h=21,19;box=(0,6,19,19)
  if neg:txt=rng.choice(['','x','?','1/2','x7','--'])
 bg=rng.integers(5,70,3).astype('f');fg=rng.integers(150,255,3).astype('f')
 font=fonts[int(rng.integers(len(fonts)))]
 maxw=box[2]-box[0];maxh=box[3]-box[1];th=int(rng.integers(5,maxh))
 m=render_text(font,txt,maxw,th)
 # Horizontal squeeze simulates small streamed HUD glyphs.
 m=m.resize((max(1,round(m.width*rng.uniform(.72,1))),m.height),Image.Resampling.BILINEAR)
 M=Image.new('L',(w,h));x=box[0]+int(rng.integers(max(1,maxw-m.width+1)));y=box[1]+int(rng.integers(max(1,maxh-m.height+1)))
 if txt:M.paste(m,(x,y))
 if field=='lobby.level' and not neg:
  m2=render_text(font,'Lvl.',14,th);M.paste(m2,(0,y))
 # Generic HUD background lines and occasional nonfield clutter.
 mask=np.asarray(M,dtype=np.float32)[...,None]/255.
 a=bg[None,None,:]+mask*(fg-bg)[None,None,:]+rng.normal(0,rng.uniform(1,12),(h,w,3))
 if rng.random()<.35:a[0,:,:]+=rng.uniform(10,85)
 im=Image.fromarray(np.uint8(np.clip(a,0,255))).filter(ImageFilter.GaussianBlur(float(rng.uniform(0,.5))))
 b=io.BytesIO();im.save(b,'JPEG',quality=int(rng.integers(30,98)));b.seek(0);return Image.open(b).convert('RGB'),None if neg else truth
def route(t,p,policy):
 if policy=='tiny':return t
 if policy=='pp90':return p
 if policy=='agreement':return t if t is not None and t==p else None
 if policy=='union':return t if p is None else p if t is None or p==t else None
 raise ValueError(policy)
def stats(rows,policy):
 ans={'visible':0,'hidden':0,'correct':0,'wrong':0,'abstain_visible':0,'false_accept_hidden':0}
 for r in rows:
  pol=policy[r['field']] if isinstance(policy,dict) else policy
  out=route(r['tiny'],r['pp'],pol);g=r['gold']
  if g is None:ans['hidden']+=1;ans['false_accept_hidden']+=int(out is not None)
  else:ans['visible']+=1;ans['correct' if out==g else 'abstain_visible' if out is None else 'wrong']+=1
 n=ans['correct']+ans['wrong']+ans['false_accept_hidden']
 ans['accepted_precision']=ans['correct']/n if n else None
 ans['visible_correct_coverage']=ans['correct']/ans['visible'] if ans['visible'] else None
 return ans
def cohort(seed,fonts,n,reader):
 rng=np.random.default_rng(seed);rr=[]
 for i in range(n):
  f=FIELDS[i%3];im,g=synthetic(rng,f,fonts);a=tiny(im,f);b,s,reason=accept(candidate(reader,im,f),.90,2)
  rr.append({'index':i,'field':f,'gold':g,'tiny':a['value'],'pp':b})
 return rr
def main():
 reader=Reader();cal=cohort(781280,CF,600,reader);print('cal complete',flush=True)
 selected={}
 for f in FIELDS:
  rr=[r for r in cal if r['field']==f]
  candidates=[(p,stats(rr,p)) for p in POLICIES]
  # Select only on the generated calibration cohort.
  eligible=[(p,st) for p,st in candidates if st['accepted_precision'] is not None and st['accepted_precision']>=.985 and st['false_accept_hidden']==0 and st['correct']>=20]
  selected[f]=max(eligible,key=lambda x:x[1]['correct'])[0] if eligible else 'agreement'
 test=cohort(781281,TF,600,reader)
 base=HERE.parent
 tr=json.loads((base/'sequence-ocr/historical-tiny-predictions.json').read_text())
 # Stored format may be list or {"records": list}. Values must be typed.
 rr=tr if isinstance(tr,list) else tr['records']
 def key(a):return a['source_sha256'],a['field']
 def val(a):
  return a.get('value',a.get('normalized_candidate',a.get('candidate')))
 tiny_map={key(r):val(r) for r in rr}
 pp_map={key(r):r['candidate'] for r in json.loads((HERE/'historical-predictions.json').read_text())}
 gt=json.loads((base/'root-benchmark/frozen-ground-truth.json').read_text())
 hist=[dict(field=r['field'],gold=r['manual_ground_truth'],tiny=tiny_map[key(r)],pp=pp_map[key(r)]) for r in gt]
 result={'scope':'independent original generated fixed-crop stress and repeatedly seen historical development; no real labels used for policy selection','seeds':{'calibration':781280,'test':781281},'calibration_fonts':CF,'test_fonts':TF,'selected_per_field_policy':selected,'calibration':{p:stats(cal,p) for p in POLICIES}|{'selected':stats(cal,selected)},'test':{p:stats(test,p) for p in POLICIES}|{'selected':stats(test,selected)},'historical_development':{p:stats(hist,p) for p in POLICIES}|{'selected':stats(hist,selected)}}
 (HERE/'fusion-metrics.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
