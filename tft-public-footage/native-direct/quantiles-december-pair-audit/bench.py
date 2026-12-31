"""Existing opt-in quantiles, unchanged December-development whole-route parity."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
affinity=False
try:
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});affinity=True
except (AttributeError,OSError):pass
import importlib.util,hashlib,json,sys,statistics,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DIRECT=HERE.parent
Q=DIRECT/'exact-geometry-quantiles-v1'
SRC=ROOT/'tft-vnext-train/modern-hud-qa/december-phase-hud-diagnostic/PRIVATE-prediction-inputs.json'
RAW=ROOT/'tft-vnext-train/modern-global-acquisition/private'
PINS={
'worker.py':'07391abdf51e51a07c6f3c8844eec09d0bac8f56286e48d336020be3f9e7aa37',
'hud_roi_quantiles_v1.py':'aadf5c0ea4d41cdb00458c030ba3b85de7cac1ec4aaefb35c1cc2e05135e9db5'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def untimed(x):
    if isinstance(x,dict):return {k:untimed(v) for k,v in x.items() if k not in ('elapsed_ms','phase_ms')}
    if isinstance(x,list):return [untimed(v) for v in x]
    return x
def canon(x):return json.dumps(untimed(x),sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def stats(v):return {'n':len(v),'p50_ms':round(statistics.median(v),3),'p95_ms':round(float(np.quantile(v,.95)),3)}
def controls():
    im=Image.new('RGB',(1280,720),(32,70,91));d=ImageDraw.Draw(im)
    d.rectangle((0,0,1279,45),fill=(26,37,45));d.rectangle((494,29,785,34),fill=(75,185,213));d.rectangle((505,6,531,18),fill=(214,210,195))
    matte=Image.new('RGB',(1440,810));matte.paste(im,(80,45))
    return [im,matte]
def paired():
    for n,h in PINS.items():
        if sha(Q/n)!=h:raise ValueError('existing opt-in code changed')
    if sha(DIRECT/'native720_viewport_exact.py')!='82048529bd00088d89ff357888af6f6b03ce31d8f495ccec53ce28bee7368c9e':raise ValueError('outer router changed')
    sys.path.insert(0,str(Q))
    spec=importlib.util.spec_from_file_location('pinned_quantile_worker',Q/'worker.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
    a,b=w.paired() # single dedicated shared fixed-thread compact reader
    import native720_viewport_exact as route
    # Same automatic viewport and guard, quantile function from original
    # existing opt-in package. Never compose with rejected delta buffer.
    return lambda x:route.predict_with(x,a),lambda x:route.predict_with(x,b)
def run():
    if sha(SRC)!='e4d7c86930af3cc4dc136967ad4baceae81ce283b23d6eb423582a9f47e2827c':raise ValueError('private input set changed')
    rows=json.loads(SRC.read_bytes())['rows'];ims=[]
    for r in rows:
        p=(RAW/r['filename']).resolve()
        if not p.is_relative_to(RAW.resolve()) or sha(p)!=r['sha256']:raise ValueError('frozen source changed')
        with Image.open(p) as im:
            if im.size!=(1280,720):raise ValueError('raster changed')
            ims.append(im.convert('RGB'))
    if len(ims)!=4:raise ValueError('wrong cohort')
    funcs=paired();result={}
    for name,cases in [('disclosed_december_previews',ims),('generated_geometry_controls',controls())]:
        base=[]
        for im in cases:
            z=canon(funcs[0](im));base.append(z)
            if canon(funcs[1](im))!=z:raise ValueError('warmup mismatch')
        vals=[[],[]];count=0
        for j in range(24):
            for i,im in enumerate(cases):
                for arm in ((i+j)%2,1-(i+j)%2):
                    t=time.perf_counter_ns();z=funcs[arm](im);ms=(time.perf_counter_ns()-t)/1e6
                    if canon(z)!=base[i]:raise ValueError('nested frozen result mismatch')
                    vals[arm].append(ms)
                count+=1
        result[name]={'paired_exact_outputs':count,'baseline':stats(vals[0]),'existing_opt_in_quantiles':stats(vals[1])}
    return {'scope':'Existing quantile opt-in reproduced on disclosed December dev previews and generated matte/full raster fixtures; no accuracy, training, new algorithm or default changes. Single shared model session, balanced interleaved warm full automatic route excluding image decode/session load.','one_core_affinity':affinity,'numpy':np.__version__,'new_algorithm':False,'results':result}
if __name__=='__main__':print(json.dumps(run(),indent=2,allow_nan=False))
