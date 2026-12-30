"""Explicit readers; no media/weight downloads. Fine-tuned real weights are user-private.
Only one OCR reader per process, avoid module namespace collisions.
"""
import importlib,sys
from pathlib import Path
import numpy as np
from contracts import *
def import_from(directory,name):
 directory=Path(directory).resolve();sys.path.insert(0,str(directory))
 mod=importlib.import_module(name)
 require(Path(mod.__file__).resolve().is_relative_to(directory),'module resolved outside expected directory: '+name)
 return mod
class RealReader:
 def __init__(self,workspace,manifest):
  root=Path(manifest).resolve().parent;data=read(manifest)
  weights=data.get('weights')
  require(isinstance(weights,list) and len(weights)==3,'private result manifest must list three pinned model weights')
  self.hashes=pin(root,weights);self.params={}
  d=Path(workspace)/'tft-vnext-train/sequence-ocr'
  self.o=import_from(d,'train_ocr')
  self.meta={'reader':'private-real-still','rule':'fixed prior synthetic temperature/threshold, private real-still weights, no calibration claim','manifest_sha256':sha(manifest),'model_artifacts_sha256':self.hashes,'feature_code_sha256':sha(d/'train_ocr.py'),'derived_real_weights_publication_allowed':False}
  for f in FIELDS:
   entries=[e for e in weights if Path(e['path']).name==f.replace('.','_')+'-PRIVATE-still-finetuned.npz']
   require(len(entries)==1,'missing/duplicate field weight')
   with np.load(contained(root,entries[0]['path']),allow_pickle=False) as z:
    p=[z[f'p{i}'] for i in range(6)];temp=float(z['temp']);thr=float(z['threshold'])
   require(all(a.dtype.kind=='f' and np.isfinite(a).all() for a in p),'invalid weight arrays')
   require(all(p[j].ndim==2 and p[j+1].shape==(p[j].shape[1],) for j in (0,2,4)) and p[0].shape[1]==p[2].shape[0] and p[2].shape[1]==p[4].shape[0],'invalid neural network shape')
   require(math.isfinite(temp) and temp>0 and math.isfinite(thr) and 0<=thr<=1,'invalid fixed prior calibration scalar')
   self.params[f]=(p,temp,thr)
 def __call__(self,crop,f):
  require(f in self.params and compatible(f,crop),'unsupported reviewed legacy geometry')
  w,h=crop.size
  b=(4,1,w-5,min(14,h)) if f==FIELDS[0] else (15,6,min(30,w),h) if f==FIELDS[1] else (0,6,w-2,h)
  roi=crop.crop(b);x,_=self.o.to_features(roi,16/9);p,temp,thr=self.params[f]
  raw,scores=self.o.decode(self.o.forward(x[None,:],p)[0],'stage' if f==FIELDS[0] else 'numeric',temp);v=raw[0];s=float(scores[0]);score_value(s)
  reason='accepted'
  if v is None:reason='invalid_or_blank_sequence'
  elif s<thr:v=None;reason='below_fixed_prior_score'
  elif f!=FIELDS[0]:
   v=int(v)
   if f==FIELDS[1] and not 1<=v<=10:v=None;reason='invalid_level'
  field_value(f,v)
  return dict(value=v,score=s,reason=reason,score_type='raw slot product score at inherited operating point; not real calibrated probability',tight_roi_relative_xyxy=list(b),tight_roi_rgb_sha256=rgbhash(roi),threshold=thr)
class PretrainedReader:
 def __init__(self,workspace,kind):
  d=Path(workspace)/'tft-vnext-train/pretrained-ocr';m=d/'model-manifest.json';data=read(m)
  name='PP-OCRv6_rec_tiny.onnx' if kind=='pp-tiny' else 'PP-OCRv6_rec_medium.onnx'
  entries=[{**x,'path':x['name']} for x in data['models'] if x['name']==name];require(len(entries)==1,'missing pinned model')
  hashes=pin(d,entries)
  # Load exact verified ONNX bytes; no second pathname read or network.
  raw=(d/name).read_bytes();require(hashlib.sha256(raw).hexdigest()==entries[0]['sha256'],'loaded ONNX hash mismatch')
  probe=import_from(d,'probe');reader=object.__new__(probe.Reader)
  opt=probe.ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1
  reader.s=probe.ort.InferenceSession(raw,sess_options=opt,providers=['CPUExecutionProvider'])
  reader.vocab=['']+reader.s.get_modelmeta().custom_metadata_map['character'].splitlines()+[' ']
  threshold=.90 if kind=='pp-tiny' else .50
  def predict(crop,field):
   v,s,reason=probe.accept(probe.candidate(reader,crop,field),threshold,2)
   return dict(value=v,score=s,reason=reason,score_type='uncalibrated CTC agreement across preprocessing views',synthetic_threshold=threshold)
  self.predict=predict
  self.meta={'reader':kind,'rule':'synthetic-selected agreement gate only; not TFT calibrated','manifest_sha256':sha(m),'model_artifacts_sha256':hashes,'code_sha256':{'probe.py':sha(d/'probe.py')}}
 def __call__(self,crop,f):
  d=self.predict(crop,f);return {k:d.get(k) for k in ('value','score','reason','score_type','synthetic_threshold')}
class EntityReader:
 def __init__(self,workspace,expected):
  d=Path(workspace)/'tft-vnext-train/entity-localization/v2';p=d/'weights.npz'
  require(validhash(expected) and sha(p)==expected,'entity weight hash mismatch')
  raw=p.read_bytes();require(hashlib.sha256(raw).hexdigest()==expected,'loaded entity weight hash mismatch')
  mod=import_from(d,'predict_frame');weights=import_from(d,'weights');self.m,self.cut=weights.load(io.BytesIO(raw));self.run=mod.run_mode
  self.meta={'reader':'entity-marker-v2','weights_sha256':expected,'mode':'learned-marker-heuristic-body','candidate_list_complete':False,'identity_confidence':None,'code_sha256':{n:sha(d/n) for n in ['predict_frame.py','weights.py','localize.py']}}
 def __call__(self,img):
  data=self.run(np.asarray(img.convert('RGB')),self.m,self.cut,self.meta['mode']);out=[]
  for r in data:
   require(box_valid(r['marker_xyxy'],img.size),'invalid integer marker box')
   require(continuous_box_valid(r['estimated_body_xyxy'],img.size),'invalid continuous estimated body box')
   score_value(r['marker_score'])
   require(all(r[k]=='unknown' for k in ['zone','occupancy','entity_kind']) and r['evidence_status']=='unreviewed_candidate','entity identity/occupancy speculation')
   out.append({k:r[k] for k in ('marker_xyxy','estimated_body_xyxy','marker_score','zone','occupancy','entity_kind','evidence_status')})
  return out
class FrozenPriorReader(RealReader):
 """Exact pre-finetune checkpoint selected in real-still study, separate from agreement heuristic."""
 def __init__(self,workspace,manifest):
  super().__init__(workspace,manifest)
  data=read(manifest);d=Path(workspace)/'tft-vnext-train/sequence-ocr';hashes={}
  for f in FIELDS:
   entry=next(e for e in data['weights'] if Path(e['path']).name==f.replace('.','_')+'-PRIVATE-still-finetuned.npz')
   path=d/('gold-variant' if f==FIELDS[2] else 'tiny-variant')/('stage-weights.npz' if f==FIELDS[0] else 'numeric-weights.npz')
   require(sha(path)==entry['prior_sha256'],'frozen prior digest mismatch')
   raw=path.read_bytes();require(hashlib.sha256(raw).hexdigest()==entry['prior_sha256'],'loaded frozen prior hash mismatch')
   with np.load(io.BytesIO(raw),allow_pickle=False) as z:p=[z[f'p{i}'] for i in range(6)];t,th=float(z['temp']),float(z['threshold'])
   require((t,th)==self.params[f][1:],'fine-tune comparison changed fixed operating point')
   self.params[f]=(p,t,th);hashes[str(path.relative_to(d))]=sha(path)
  self.meta['reader']='frozen-prior';self.meta['rule']='synthetic checkpoint at exactly inherited operating point';self.meta['prior_artifacts_sha256']=hashes
