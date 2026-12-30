"""Timing diagnostic for candidate-only CPU inference, excluding image generation and weight loading."""
import time,json,hashlib
from pathlib import Path
import numpy as np,joblib
from model import candidate
from render import generate
P=Path(__file__).resolve().parent
def bench(name,fn):
 # Fixed generated scenes; PIL decode or source acquisition is excluded.
 pics=[generate('test',i)[0] for i in range(28)]
 for im in pics[:3]:fn(im)
 ms=[]
 for im in pics[3:]:
  a=time.perf_counter();fn(im);ms.append((time.perf_counter()-a)*1000)
 return {'arm':name,'frames':len(ms),'median_ms':round(float(np.median(ms)),3),'p95_ms':round(float(np.quantile(ms,.95)),3),'max_ms':round(max(ms),3),'excludes':'render/decode, model loading, downstream OCR, tracking, IO; one frame per call; shared CPU load may vary'}
if __name__=='__main__':
 basepath=P/'layout-gate.joblib'
 m=json.loads((P/'manifest.json').read_text())
 assert hashlib.sha256(basepath.read_bytes()).hexdigest()==m['weights_sha256']
 base=joblib.load(basepath);r=[bench('global_original',lambda im:candidate(base,im))]
 regpath=P/'regional/regional-gate.joblib'
 if regpath.exists():
  from regional import regional_candidate
  ma=json.loads((P/'regional/manifest.json').read_text());assert hashlib.sha256(regpath.read_bytes()).hexdigest()==ma['regional_weight_sha256']
  reg=joblib.load(regpath);r.append(bench('regional',lambda im:regional_candidate(base,reg,im)))
 (P/'timing.json').write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
