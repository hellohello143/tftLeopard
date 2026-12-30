"""Independent fixed prior marker/body candidate replay on newer predeclared 18. No reference read."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent;ROOT=P.parent;E=ROOT.parent;S=E.parent/'modern-global-acquisition/private'
sys.path.insert(0,str(E/'v2'));from weights import load
sys.path.insert(0,str(E/'optimization/code'));from optimized_proposals_v2 import detect_hybrid
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rfiles=[E/'v2/localize.py',E/'v2/weights.py',E/'v2/weights.npz',E/'optimization/code/optimized_proposals_v2.py']
digests={str(p.relative_to(E)):sha(p) for p in rfiles}
m,cut=load(E/'v2/weights.npz');p=ROOT/'private/predeclared-18-inputs.json';rows=[]
for q in json.loads(p.read_text())['rows']:
 f=S/q['source_file'];assert sha(f)==q['source_sha256'];z=np.asarray(Image.open(f).convert('RGB'));assert z.shape==(720,1280,3)
 def run():
  rr=detect_hybrid(z,m,cut)
  for v in rr:v['source_body_xyxy']=v['estimated_body_xyxy']
  return rr
 first=run();times=[]
 for _ in range(3):
  t=time.perf_counter_ns();reg=run();times.append((time.perf_counter_ns()-t)/1e6);assert reg==first
 rows.append(dict(source_sha256=q['source_sha256'],cohort=q['cohort'],source_dimensions=[1280,720],status='diagnostic_candidate_only',candidates=first,timing_ms=times))
assert all(sha(E/k)==v for k,v in digests.items())
out=ROOT/'private/baseline-18-predictions.json';out.write_text(json.dumps(dict(scope='frozen prior V2 optimized candidate-only comparison; no truth read',implementation_digests=digests,input_sha256=sha(p),rows=rows),indent=2)+'\n')
