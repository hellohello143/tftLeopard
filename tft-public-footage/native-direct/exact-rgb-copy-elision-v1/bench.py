"""Fixed 16 AB/BA pairs and 8 A/A noise pairs, one core, two fresh processes."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
affinity=False
try:os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});affinity=True
except (AttributeError,OSError):pass
import hashlib,json,time,statistics
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from worker import paired
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
SRC=ROOT/'tft-vnext-train/modern-hud-qa/december-phase-hud-diagnostic/PRIVATE-prediction-inputs.json'
RAW=ROOT/'tft-vnext-train/modern-global-acquisition/private'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(z):
    def f(x):
        if isinstance(x,dict):return {k:f(v) for k,v in x.items() if k not in ('elapsed_ms','phase_ms')}
        if isinstance(x,list):return [f(v) for v in x]
        return x
    return json.dumps(f(z),sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def cg():
    try:return {k:int(v) for k,v in (ln.split() for ln in Path('/sys/fs/cgroup/cpu.stat').read_text().splitlines())}
    except (OSError,ValueError):return None
def stats(v):
    return {'n':len(v),'p50':round(statistics.median(v),3),'p95':round(float(np.quantile(v,.95)),3)}
def controls():
    a=Image.new('RGB',(1280,720),(32,70,91));d=ImageDraw.Draw(a);d.rectangle((0,0,1279,45),fill=(26,37,45));d.rectangle((494,29,785,34),fill=(75,185,213));d.rectangle((505,6,531,18),fill=(214,210,195))
    z=Image.new('RGB',(1440,810));z.paste(a,(80,45))
    return [a,z,Image.new('L',(1280,720),127)]
def compare(fns,ims,refs,n):
    wall=[[],[]];cpu=[[],[]];blocks=[]
    for j in range(n):
        for i,im in enumerate(ims):
            for a in ((i+j)%2,1-(i+j)%2):
                t=time.perf_counter_ns();ct=time.process_time_ns();z=fns[a](im);c=(time.process_time_ns()-ct)/1e6;ms=(time.perf_counter_ns()-t)/1e6
                if canon(z)!=refs[i]:raise ValueError('exact nested output mismatch')
                wall[a].append(ms);cpu[a].append(c)
        if (j+1)%4==0:
            nblock=len(ims)*4;b=[float(np.quantile(x[-nblock:],.95)) for x in wall];blocks.append(round(b[1]/max(b[0],1e-9),4))
    return {'paired_outputs':len(wall[0]),'wall_ms':[stats(v) for v in wall],'process_cpu_ms':[stats(v) for v in cpu],'process_cpu_total_ms':[round(sum(v),3) for v in cpu],'block_p95_second_over_first':blocks}
def run():
    if sha(SRC)!='e4d7c86930af3cc4dc136967ad4baceae81ce283b23d6eb423582a9f47e2827c':raise ValueError('inputs changed')
    ims=[]
    for z in json.loads(SRC.read_bytes())['rows']:
        p=(RAW/z['filename']).resolve()
        if not p.is_relative_to(RAW.resolve()) or sha(p)!=z['sha256']:raise ValueError('source hash changed')
        with Image.open(p) as im:ims.append(im.convert('RGB'))
    if len(ims)!=4:raise ValueError('cohort mismatch')
    a,b,*_=paired();result={};before=cg()
    for nm,cases in [('disclosed_december_previews',ims),('generated_geometry_controls',controls())]:
        input_bytes=[im.tobytes() for im in cases];ref=[]
        for im in cases:
            z=canon(a(im));ref.append(z)
            if canon(b(im))!=z:raise ValueError('warm mismatch')
        noise=compare((a,a),cases,ref,8)
        experiment=compare((a,b),cases,ref,16)
        if any(x!=im.tobytes() for x,im in zip(input_bytes,cases)):raise ValueError('input mutated')
        result[nm]={'A_A_noise':noise,'A_B_experiment':experiment,'input_bytes_unchanged':True}
    after=cg()
    return {'scope':'Engineering only four previously disclosed December previews and three generated viewport controls; no labels, accuracy, new training or default change. A/A and A/B fixed pairs, same one-core session, decoded inputs only.','affinity_one_core':affinity,'cgroup_cpu_stat_delta':{k:after[k]-before[k] for k in before.keys()&after.keys()} if before is not None and after is not None else None,'cgroup_caution':'cgroup counters are shared-host context, not exclusively this process','results':result}
if __name__=='__main__':print(json.dumps(run(),indent=2))
