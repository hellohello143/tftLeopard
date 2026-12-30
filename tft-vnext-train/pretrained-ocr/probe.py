#!/usr/bin/env python3
"""Pinned local PP-OCRv6 Tiny recognition-only probe. No external inference, no real-image training."""
import argparse, hashlib, io, json, math, os, pathlib, re, sys, time
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'private_deps'))
import onnxruntime as ort
EXPECTED='e16e242de5937ad92609223f19bc2aff3727ee40b095f996907c24749bad251b'
MODEL=HERE/'PP-OCRv6_rec_tiny.onnx'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def roi_hash(im):
 im=im.convert('RGB');return hashlib.sha256(f"RGB:{im.width}x{im.height}:".encode()+im.tobytes()).hexdigest()
class Reader:
 def __init__(self):
  assert sha(MODEL)==EXPECTED
  opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1
  self.s=ort.InferenceSession(str(MODEL),sess_options=opt,providers=['CPUExecutionProvider'])
  char=self.s.get_modelmeta().custom_metadata_map['character'].splitlines()
  self.vocab=['']+char+[' ']
 def read(self,im):
  im=im.convert('RGB')
  w=min(320, max(1, math.ceil(48*im.width/im.height)))
  arr=np.asarray(im.resize((w,48),Image.Resampling.BILINEAR),dtype=np.float32)[:,:,::-1]
  norm=arr.transpose((2,0,1))/127.5-1
  inp=np.zeros((1,3,48,320),dtype=np.float32);inp[0,:,:,:w]=norm
  o=self.s.run(None,{'x':inp})[0][0]
  assert o.shape[-1]==len(self.vocab),(o.shape,len(self.vocab))
  # Recognition output is CTC per-timestep distribution from pinned ONNX graph.
  if np.min(o)<0 or not np.allclose(o.sum(axis=-1),1,atol=1e-3):
   x=o-o.max(axis=-1,keepdims=True);o=np.exp(x);o/=o.sum(axis=-1,keepdims=True)
  idx=o.argmax(-1);ps=o[np.arange(len(idx)),idx];keep=(idx!=0)&np.r_[True,idx[1:]!=idx[:-1]]
  return ''.join(self.vocab[i] for i in idx[keep]),float(np.mean(ps[keep])) if keep.any() else 0.0
def value(f,s):
 s=s.strip().replace('‐','-').replace('–','-')
 if f=='phase.round_raw':
  s=re.sub(r'\s','',s)
  return s if re.fullmatch(r'[1-9]-[1-9]',s) else None
 if f=='lobby.level':
  x=re.fullmatch(r'(?:lvl\.?\s*)?(10|[1-9])',s,flags=re.I)
  return int(x.group(1)) if x else None
 return int(s) if re.fullmatch(r'0|[1-9][0-9]{0,2}',s) else None
def views(crop):
 # Fixed raw view + aspect-restored view + contrast-enhanced white-on-dark text view.
 yield 'raw',crop
 yield 'aspect_16x9',crop.resize((max(1,crop.width*2),max(1,round(crop.height*1.125))),Image.Resampling.LANCZOS)
 gray=ImageOps.autocontrast(ImageOps.invert(ImageOps.grayscale(crop)),cutoff=2)
 gray=gray.resize((gray.width*4,max(1,round(gray.height*2.25))),Image.Resampling.LANCZOS)
 yield 'contrast',ImageOps.expand(gray,4,fill=255).convert('RGB')
def candidate(reader,crop,f):
 out=[]
 for n,im in views(crop):
  s,score=reader.read(im);out.append(dict(view=n,raw=s,score=score,value=value(f,s)))
 return out
def accept(attempts,t=.85,votes=2):
 valid={}
 for a in attempts:
  if a['value'] is not None and a['score']>=t:valid.setdefault(a['value'],[]).append(a['score'])
 if len(valid)!=1:return None,None,'no_unambiguous_consensus'
 k,ss=next(iter(valid.items()))
 if len(ss)<votes:return None,None,'insufficient_agreement'
 return k,float(min(ss)),'accepted_view_consensus'
def gen(rng,f,fonts):
 hidden=rng.random()<.18
 if f=='phase.round_raw':
  expected=f"{rng.integers(1,10)}-{rng.integers(1,10)}";text=expected
  if hidden:text=rng.choice(['','?','8','1/2','2:3','--','11-5','ABC'])
 elif f=='lobby.level':
  expected=int(rng.integers(1,11));text=f"Lvl. {expected}" if rng.random()<.65 else str(expected)
  if hidden:text=rng.choice(['','Lvl.','?','IX','11','-'])
 else:
  expected=int(rng.integers(0,150));text=str(expected)
  if hidden:text=rng.choice(['','-','x','0/3','7x','5-5','?'])
 font=ImageFont.truetype(str(fonts[int(rng.integers(len(fonts)))]),48)
 if text:
  b=font.getbbox(text);mask=Image.new('L',(max(1,b[2]-b[0]),max(1,b[3]-b[1])))
  ImageDraw.Draw(mask).text((-b[0],-b[1]),text,font=font,fill=255)
 else:mask=Image.new('L',(40,15))
 native_h=int(rng.integers(6,22));sq=float(rng.uniform(.55,1.0))
 mask=mask.resize((max(1,round(native_h*mask.width/mask.height*sq)),native_h),Image.Resampling.LANCZOS)
 px=int(rng.integers(2,7));py=int(rng.integers(1,5));w=mask.width+2*px;h=mask.height+2*py;m=Image.new('L',(w,h));m.paste(mask,(px,py))
 bg=np.array(rng.integers(5,55,3),dtype=np.float32).reshape(1,1,3)
 fg=np.array(rng.integers(170,255,3),dtype=np.float32).reshape(1,1,3)
 a=bg+np.asarray(m)[...,None]/255.*(fg-bg)+rng.normal(0,rng.uniform(.5,7),(h,w,3))
 im=Image.fromarray(np.uint8(np.clip(a,0,255))).filter(ImageFilter.GaussianBlur(float(rng.uniform(0,.55))))
 buf=io.BytesIO();im.save(buf,'JPEG',quality=int(rng.integers(28,95)));buf.seek(0);im=Image.open(buf).convert('RGB')
 return im,None if hidden else expected
FIELDS=('phase.round_raw','lobby.level','economy.gold')
def metrics(rows,t,votes):
 out={}
 for f in (*FIELDS,'overall'):
  rr=[a for a in rows if f=='overall' or a['field']==f];counts=dict(visible=0,hidden=0,correct=0,wrong=0,abstained=0,hidden_false_accept=0)
  for r in rr:
   x,_,_=accept(r['attempts'],t,votes);truth=r['gold']
   if truth is None:
    counts['hidden']+=1;counts['hidden_false_accept']+=int(x is not None)
   else:
    counts['visible']+=1
    counts['abstained' if x is None else 'correct' if x==truth else 'wrong']+=1
  acc=counts['correct']+counts['wrong']+counts['hidden_false_accept']
  counts.update(precision=counts['correct']/acc if acc else None,visible_correct_coverage=counts['correct']/counts['visible'] if counts['visible'] else None)
  out[f]=counts
 return out
def synthetics(reader,seed,fonts,n):
 rng=np.random.default_rng(seed);rows=[]
 for i in range(n):
  f=FIELDS[i%3];im,gold=gen(rng,f,fonts)
  rows.append(dict(field=f,gold=gold,attempts=candidate(reader,im,f)))
 return rows
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--synthetic-count',type=int,default=450);a=ap.parse_args()
 reader=Reader()
 cf=[pathlib.Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),pathlib.Path('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'),pathlib.Path('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')]
 tf=[pathlib.Path('/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'),pathlib.Path('/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'),pathlib.Path('/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf')]
 assert all(p.exists() for p in cf+tf)
 cal=synthetics(reader,826230,cf,a.synthetic_count);test=synthetics(reader,826231,tf,a.synthetic_count)
 # Threshold selection solely on calibration, using fixed 2/3 agreeing views; choose maximal correct count with no false positives and >98% accepted precision.
 grid=[]
 for t in [.50,.65,.75,.80,.85,.90,.95,.98,.99]:
  mm=metrics(cal,t,2)['overall'];grid.append((t,mm));print('cal',t,mm,flush=True)
 eligible=[(t,mm) for t,mm in grid if mm['precision'] is not None and mm['precision']>=.98 and mm['hidden_false_accept']==0 and mm['correct']>=15]
 if eligible:t,maxcal=max(eligible,key=lambda x:(x[1]['correct'],-x[0]));gate='synthetic_calibration_only'
 else:t=.85;maxcal=metrics(cal,t,2)['overall'];gate='no_calibration_candidate_passed_exploratory_fixed_gate_only'
 summary={'model_sha256':EXPECTED,'onnxruntime':ort.__version__,'cal_seed':826230,'test_seed':826231,'font_paths_and_hashes':{str(p):sha(p) for p in cf+tf},'synthetic_count_each':a.synthetic_count,'threshold':t,'vote_count':2,'gate_status':gate,'calibration_grid':grid,'calibration':metrics(cal,t,2),'independent_generated_test':metrics(test,t,2)}
 # Only prediction_inputs, never truth. Score in separate pass.
 base=HERE.parent/'root-benchmark';ins=json.loads((base/'prediction-inputs.json').read_text());private=HERE.parent.parent/'tft-cloud-test/private';rows=[]
 for inp in ins:
  p=private/inp['local_name'];assert sha(p)==inp['source_sha256']
  im=Image.open(p).convert('RGB');crop=im.crop(inp['roi_xyxy']);start=time.perf_counter();attempts=candidate(reader,crop,inp['field']);v,score,reason=accept(attempts,t,2)
  rows.append({**inp,'roi_rgb_sha256':roi_hash(crop),'candidate':v,'normalized_candidate':v,'score':score,'reason':reason,'attempts':attempts,'elapsed_seconds':time.perf_counter()-start})
 (HERE/'historical-predictions.json').write_text(json.dumps(rows,indent=2))
 gold={(r['source_sha256'],r['field']):r['manual_ground_truth'] for r in json.loads((base/'frozen-ground-truth.json').read_text())}
 scored=[{**r,'gold':gold[r['source_sha256'],r['field']]} for r in rows]
 summary['historical_development']=metrics(scored,t,2)
 summary['historical_fixed_gates']={str(i):metrics(scored,i,2)['overall'] for i in [.65,.85,.95]}
 summary['median_ms_per_crop']=float(np.median([1000*r['elapsed_seconds'] for r in rows]))
 (HERE/'metrics.json').write_text(json.dumps(summary,indent=2)+'\n')
 print('FINAL',json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
