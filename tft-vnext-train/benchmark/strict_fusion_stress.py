"""Same 600 generated fixed-layout stress test as root, adding independently synthetic-calibrated strict tiny checkpoint.
Policies fixed before model calls, no historical labels or source screenshots read.
Post-hoc synthetic comparison extension; not external validation.
"""
from pathlib import Path
import sys,time
import numpy as np
from common import *
HERE=Path(__file__).resolve().parent;root=HERE.parent;pp=root/'pretrained-ocr';seq=root/'sequence-ocr'
sys.path.insert(0,str(pp));sys.path.insert(0,str(seq))
from fusion_eval import synthetic,Reader,candidate,accept,TF,FIELDS
from strict_tiny_predictor import predict_crop as strict
from tiny_predictor import predict_crop as base
def calc(rows,policy):
 def routed(r):
  a,b=r['strict'],r['pp90']
  if policy=='strict':return a
  if policy=='pp90':return b
  if policy=='base':return r['base']
  if policy=='union':return b if a is None else a if b is None or a==b else None
  if policy=='agreement':return a if a is not None and a==b else None
  raise ValueError(policy)
 v=h=c=w=neg=abst=0
 for r in rows:
  t=r['expected'];p=routed(r)
  if t is None:h+=1;neg+=int(p is not None)
  else:
   v+=1;c+=int(p==t);w+=int(p is not None and p!=t);abst+=int(p is None)
 require(c+w+abst==v,'count mismatch')
 return dict(visible=v,hidden=h,correct=c,wrong=w,abstain_visible=abst,false_accept_hidden=neg,accepted_precision=c/(c+w+neg) if c+w+neg else None,visible_correct_coverage=c/v if v else None)
files=[pp/'fusion_eval.py',pp/'probe.py',pp/'PP-OCRv6_rec_tiny.onnx',seq/'strict_tiny_predictor.py',seq/'tiny_predictor.py',seq/'strict-tiny-calibration.json',seq/'predictor.py',seq/'train_ocr.py',seq/'tiny-variant/stage-weights.npz',seq/'tiny-variant/numeric-weights.npz']
hashes={str(p.relative_to(root)):digest(p) for p in files}
rng=np.random.default_rng(781281);reader=Reader();rows=[];start=time.perf_counter()
for i in range(600):
 f=FIELDS[i%3];im,t=synthetic(rng,f,TF)
 a=base(im,f);b=strict(im,f);p,s,reason=accept(candidate(reader,im,f),.90,2)
 rows.append(dict(field=f,expected=t,base=a['value'],strict=b['value'],pp90=p))
policies=['base','strict','pp90','union','agreement']
allstats={p:calc(rows,p) for p in policies}
old=read(pp/'fusion-metrics.json')
require(allstats['base']==old['test']['tiny'],'root baseline tiny repeat differs')
require(allstats['pp90']==old['test']['pp90'],'root PP090 repeat differs')
require(hashes=={str(p.relative_to(root)):digest(p) for p in files},'artifact changed mid-run')
report=dict(scope='same root generated fixed-layout 600 test crops (not new independent lockbox); stricter synthetic-trained variant; no history read or threshold selection',seed=781281,model_artifacts=hashes,font_hashes={str(p):digest(p) for p in TF},root_fusion_report_sha256=digest(pp/'fusion-metrics.json'),reproduced_baseline_and_pp90=True,seconds=time.perf_counter()-start,overall=allstats,by_field={f:{p:calc([r for r in rows if r['field']==f],p) for p in policies} for f in FIELDS},no_source_pixels_exported=True)
dump(HERE/'strict-fusion-stress.json',report)
print(json.dumps(allstats,indent=2))
