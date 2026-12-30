"""Test exact integer sufficient-statistics replacement and full proposal parity."""
from __future__ import annotations
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,collections,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from evaluate import E,A,load,pct,sha
from native_marker import load_backend
import optimized_proposals_v2 as prior
P=Path(__file__).resolve().parent
def small_test(native):
    rng=np.random.default_rng(10);cases=0
    for h,w in ((1,1),(1,7),(9,1),(23,37),(181,255)):
        for mode in ('uniform','random','gradient'):
            if mode=='uniform':im=np.full((h,w,3),71,np.uint8)
            elif mode=='random':im=rng.integers(0,256,(h,w,3),np.uint8)
            else:im=np.arange(h*w*3,dtype=np.uint8).reshape(h,w,3)
            b=rng.uniform(-max(w,h),max(w,h)*2,(80,4));b=b.tolist()+[[0,0,w,h],[0,0,1,1],[1,1,0,0]]
            raw=im.sum(2,dtype=np.int16);v1=prior.region_features(im,b,raw);v2=native.region_features(im,b,raw)
            assert np.array_equal(v1,v2),float(np.abs(v1-v2).max());cases+=len(b)
    return cases
def run(so,refs,out,rep):
    native=load_backend(so);ncase=small_test(native);m,cut=load(E/'v2/weights.npz')
    sets={}
    for name,sub in [('PRIVATE-body-item-sprint-firstreview-frozen.json','development18'),('PRIVATE-penguin-dev-body-geometry-frozen.json','penguin_dev5'),('PRIVATE-ggfactory-body-geometry-frozen.json','ggfactory4')]:
        rows=json.loads((A/name).read_text());rows=rows if isinstance(rows,list) else rows['rows']
        sets[sub]=[((A/'private' if sub=='development18' else A)/r['source_file'],r['source_sha256']) for r in rows]
    sets['new4']=[(A/'private'/r['file'],r['sha256']) for r in json.loads(refs.read_text())['rows']]
    result={};seen=set()
    for name,rows in sets.items():
        sample={'prior':[],'native':[]};cpu={'prior':[],'native':[]};propc=0;cc=0;exact=0
        for i,(f,digest) in enumerate(rows):
            assert digest==sha(f) and digest not in seen;seen.add(digest)
            with Image.open(f) as im:rgb=np.asarray(im.convert('RGB'))
            x1,b1=prior.get_candidates(rgb);x2,b2=native.get_candidates(rgb)
            assert b1==b2 and np.array_equal(x1,x2),f.name;cc+=len(b1)
            def call(mod):
                with Image.open(f) as im:
                    arr=np.asarray(im.convert('RGB'))
                    return mod.detect_hybrid(arr,m,cut)
            wanted=call(prior);assert call(native)==wanted;propc+=len(wanted);exact+=1
            for r in range(rep):
                order=(('prior',prior),('native',native)) if (i+r)%2==0 else (('native',native),('prior',prior))
                for arm,mod in order:
                    st=time.perf_counter_ns();ct=time.process_time_ns();got=call(mod);ms=(time.perf_counter_ns()-st)/1e6;cms=(time.process_time_ns()-ct)/1e6
                    assert got==wanted;sample[arm].append(ms);cpu[arm].append(cms)
        result[name]={'frames':len(rows),'exact_feature_matrix_and_output_frames':exact,'intermediate_marker_components':cc,'prior_output_proposals':propc,
            'arms':{arm:{'warmed_calls':len(t),'p50_wall_ms':pct(t,.5),'p95_wall_ms':pct(t,.95),'p50_cpu_ms':pct(cpu[arm],.5),'p95_cpu_ms':pct(cpu[arm],.95)} for arm,t in sample.items()}}
    report={'scope':'No model/retraining change. Compares portable C region sums against NumPy for existing marker detector. On 31 source-disjoint stills verifies every 110-column feature matrix and every candidate dictionary (coordinates, rounded scores, statuses) exactly; decoded file to proposals, model load excluded; serial alternating trials on shared CPU. Does not imply all inputs supported, unit identities or 95% correctness. C falls back above 2.5 million pixels. No public screenshot, per-row output or shared binary.',
        'synthetic_edge_roi_cases':ncase,'source_sha256':sha(P/'region_stats.c'),'model_sha256':sha(E/'v2/weights.npz'),'repeat_per_arm':rep,'results':result}
    out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for k in ('so','refs','out'):a.add_argument('--'+k,type=Path,required=True)
    a.add_argument('--repeat',type=int,default=4);v=a.parse_args();run(v.so,v.refs,v.out,v.repeat)
