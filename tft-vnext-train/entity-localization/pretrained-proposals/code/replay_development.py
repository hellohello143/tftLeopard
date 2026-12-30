"""Run on already-seen source set only; candidate-only comparative development diagnostics."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import hashlib,json,sys,time
from PIL import Image
from propose import DINO,predict,sha,MODEL_SHA,T
P=Path(__file__).resolve().parent;ROOT=P.parent;E=ROOT.parent
SOURCE=T/'modern-global-acquisition/private'
inputs=E/'native-body-v3/private/predeclared-18-inputs.json';d=read=json.loads(inputs.read_text())
m=DINO();rows=[]
for i,q in enumerate(d['rows']):
 f=SOURCE/q['source_file'];assert sha(f)==q['source_sha256'];im=Image.open(f).convert('RGB');assert list(im.size)==q['source_dimensions']
 t=time.perf_counter_ns();r,metrics=predict(m,im);dur=(time.perf_counter_ns()-t)/1e6
 rows.append(dict(source_sha256=q['source_sha256'],source_dimensions=list(im.size),cohort=q['cohort'],status='diagnostic_candidate_only',candidates=r,timing_ms=[dur],phase_timing=metrics))
 print(i,len(r),round(dur),metrics['tiles'],flush=True)
out=ROOT/'private/dino-18-development-predictions.json';out.write_text(json.dumps(dict(scope='DINOv2 patch graph unsupervised proposal research; 18 already seen development examples only, no training or labels read by prediction',source_input_sha256=sha(inputs),model_sha256=MODEL_SHA,code_sha256=sha(P/'propose.py'),rows=rows),indent=2,allow_nan=False)+'\n')
