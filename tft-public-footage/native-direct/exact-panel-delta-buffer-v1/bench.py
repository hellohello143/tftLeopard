"""Predeclared 16 alternating pairs per source, one CPU budget, output hash-free aggregates."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
# Same single available core for both arms, if supported.
affinity=False
if hasattr(os,'sched_getaffinity'):
    try:
        os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
        affinity=True
    except OSError:pass
import cProfile,hashlib,json,pstats,sys,time,statistics
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from worker import paired
ROOT=Path(__file__).resolve().parents[3]
AQ=ROOT/'tft-vnext-train/modern-global-acquisition/private'
PROTOCOL=ROOT/'tft-vnext-train/modern-hud-qa/december-phase-hud-diagnostic/PRIVATE-prediction-inputs.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def without_times(x):
    if isinstance(x,dict):return {k:without_times(v) for k,v in x.items() if k not in ('elapsed_ms','phase_ms')}
    if isinstance(x,list):return [without_times(v) for v in x]
    return x
def canon(x):return json.dumps(without_times(x),sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def tt(fn,im):
    s=time.perf_counter_ns();v=fn(im)
    return v,(time.perf_counter_ns()-s)/1e6
def stats(v):
    return {'n':len(v),'p50':round(statistics.median(v),3),'p95':round(float(np.quantile(v,.95)),3)}
def controls():
    x=Image.new('RGB',(1280,720),(32,70,91));d=ImageDraw.Draw(x)
    d.rectangle((0,0,1279,45),fill=(26,37,45));d.rectangle((494,29,785,34),fill=(75,185,213));d.rectangle((505,6,531,18),fill=(214,210,195))
    z=Image.new('RGB',(1440,810));z.paste(x,(80,45))
    return [x,z]
def profile(fn,images):
    p=cProfile.Profile()
    for i in range(3):
        for im in images:
            p.enable();fn(im);p.disable()
    s=pstats.Stats(p)
    entries={}
    for (file,line,n),(cc,nc,internal,cum,_) in s.stats.items():
        if n in ('candidate_boxes_fast','panel_candidates_roi_fast','quantile','read') or n=='run' and 'onnxruntime_inference_collection.py' in file:
            if n=='read' and 'compact_pp_worker.py' not in file:continue
            k=Path(file).name+':'+n
            entries[k]={'calls':nc,'self_ms':round(internal*1000,3),'inclusive_ms':round(cum*1000,3)}
    return {'passes':3*len(images),'profiled_total_self_ms':round(s.total_tt*1000,3),'hotspot_inclusive_nonadditive':entries}
def benchmark():
    if sha(PROTOCOL)!='e4d7c86930af3cc4dc136967ad4baceae81ce283b23d6eb423582a9f47e2827c':raise ValueError('private inputs pin mismatch')
    info=json.loads(PROTOCOL.read_bytes())
    if info['manual_freeze_sha256']!='facca997fa84d02be2f008bfba3d05b23fc260ed3737da90f4fb2957fa6f09c9':raise ValueError('cohort changed')
    ims=[]
    for r in info['rows']:
        p=(AQ/r['filename']).resolve()
        if not p.is_relative_to(AQ.resolve()) or sha(p)!=r['sha256']:raise ValueError('input not bound')
        with Image.open(p) as im:ims.append(im.convert('RGB'))
    if len(ims)!=4:raise ValueError('expected four disclosed previews')
    old,new,panel0,panel1=paired()
    ct=controls();result={}
    for nm,imgs in [('disclosed_december_previews',ims),('generated_geometry_controls',ct)]:
        for im in imgs:
            if canon(old(im))!=canon(new(im)):raise ValueError('warmup output mismatch')
        hot=profile(old,imgs)
        times=[[],[]];paneltimes=[[],[]];n=0
        for rep in range(16):
            for i,im in enumerate(imgs):
                arm=[0,1] if (rep+i)%2==0 else [1,0]
                z={}
                for a in arm:
                    v,ms=tt((old,new)[a],im);z[a]=v;times[a].append(ms)
                if canon(z[0])!=canon(z[1]):raise ValueError('nested output parity failure')
                n+=1
        # Microbenchmark panel function alone on the 1280x720 inputs only;
        # source routing/matte geometry remains included in full-route timing.
        for rep in range(12):
            for i,im in enumerate(imgs):
                if im.size!=(1280,720):continue
                arm=[0,1] if (rep+i)%2==0 else [1,0];z={}
                for a in arm:
                    v,ms=tt((panel0,panel1)[a],im);z[a]=v;paneltimes[a].append(ms)
                if canon(z[0])!=canon(z[1]):raise ValueError('panel records differ')
        result[nm]={'paired_exact_outputs':n,'whole_route':{'baseline':stats(times[0]),'candidate':stats(times[1])},'panel_micro':{'baseline':stats(paneltimes[0]),'candidate':stats(paneltimes[1])},'baseline_profile':hot}
    return {'scope':'Previously disclosed December preview frames and generated viewport controls, engineering parity/efficiency only; no labels read or new accuracy. Timing excludes image decode/session startup. One dedicated shared reader, same CPU thread environment; alternate order. No default changed.','single_core_affinity':affinity,'numpy_version':np.__version__,'candidate': 'one reusable panel forward-difference work buffer per call, no pixel cache or skipped evidence','calls_per_case_per_arm':16,'results':result}
if __name__=='__main__':print(json.dumps(benchmark(),indent=2,allow_nan=False))
