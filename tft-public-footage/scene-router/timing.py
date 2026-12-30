"""Warm CPU full-frame HUD latency on already-seen engineering stills, not a new quality benchmark."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import sys,time,platform,statistics,json
from pathlib import Path
import numpy as np,joblib
from PIL import Image
from validate import get_model
from evaluate import P,W,RF,files,dump,sha
sys.path.insert(0,str(P.parent/'hud-localizer'));from localizer import raw_candidates
sys.path.insert(0,str(P.parent/'training'));from private_still_predictor import predict_crop
from router import route

def main():
    _,real,synth=get_model();h=P.parent/'hud-localizer/private';f=json.loads((h/'freeze.json').read_text());assert sha(h/'model.joblib')==f['model_sha256'];loc=joblib.load(h/'model.joblib')
    paths=[RF/'private'/r['local_name'] for r in files('test')];frames=[Image.open(p).convert('RGB') for p in paths]
    for im in frames:
        x=route(real,synth,im,include_probe=False);z=route(real,synth,im,include_probe=True)
        assert all(x[k]==z[k] for k in ['scene','allowed_fields','score','support_distance'])
    def run(im,probe):
        t=time.perf_counter_ns();r=route(real,synth,im,include_probe=probe);t1=time.perf_counter_ns();l=raw_candidates(loc,im);t2=time.perf_counter_ns();v={}
        for field,p in l.items():
            if p['roi'] is None or field not in r['allowed_fields']:continue
            crop=im.crop(p['roi']);v[field]=predict_crop(crop,field)
        t3=time.perf_counter_ns();return [(t1-t)/1e6,(t2-t1)/1e6,(t3-t2)/1e6,(t3-t)/1e6],v
    # Warm all models. Measure decoded full-frame (all 3 HUD inputs); container, no GPU.
    for im in frames:run(im,True);run(im,False)
    result={}
    for probe in (True,False):
        a=[];counts=[]
        for _ in range(8):
            for im in frames:
                tt,v=run(im,probe);a.append(tt);counts.append(len(v))
        a=np.asarray(a);result['with_synthetic_probe' if probe else 'without_synthetic_probe']={k:{'p50_ms':round(float(np.percentile(a[:,j],50)),3),'p95_ms':round(float(np.percentile(a[:,j],95)),3),'mean_ms':round(float(a[:,j].mean()),3),'max_ms':round(float(a[:,j].max()),3)} for j,k in enumerate(['scene','localizer','ocr_three_fields','total'])};result['with_synthetic_probe' if probe else 'without_synthetic_probe']['samples']=len(a);result['with_synthetic_probe' if probe else 'without_synthetic_probe']['fields_per_frame']=dict(__import__('collections').Counter(counts))
    # Separate JPEG decode latency (filesystem warm). No I/O, VOD decoding, entities, tracking, or static data in main timer.
    dec=[]
    for _ in range(8):
        for p in paths:
            t=time.perf_counter_ns();im=Image.open(p).convert('RGB');dec.append((time.perf_counter_ns()-t)/1e6)
    result['decode_jpeg_separate']={'p50_ms':round(float(np.percentile(dec,50)),3),'p95_ms':round(float(np.percentile(dec,95)),3)}
    result['scope']='Warm CPU on 7 already-seen square historical engineering test stills, repeated 8 times per arm; decoded RGB; scene+layout+private OCR candidate, no full entity model or VOD processing. No quality evaluation on new source.';result['threads']='BLAS/OMP configured one before imports, private_still_predictor may set env to 2 after initialization';result['platform']=platform.platform();result['model_probe_equivalent_routes']=True
    dump(P/'timing.json',result);print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
