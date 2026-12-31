"""Matched-resolution generated tensor candidate timing and fresh-process peak CPU RSS."""
import argparse,json,resource,subprocess,sys,time
from pathlib import Path
import numpy as np
from learned import module
from fixtures import sha
P=Path(__file__).resolve().parent
SHAPES=((1152,640),(1280,720))
def input_for(torch,w,h):
    return torch.rand(3,h,w,generator=torch.Generator().manual_seed(70000+w+h))
def load(base,arm):
    m=module('resource_'+arm,arm);folder=base/'common'/arm/'model'
    t,model,meta=m.load_model(folder,'cpu',2,sha(folder/'metadata.json'))
    return m,t,model
def proc_rss_kib(field):
    for line in Path('/proc/self/status').read_text().splitlines():
        if line.startswith(field+':'):return int(line.split()[1])
    raise ValueError('RSS unreported')
def rss_worker(base,arm,w,h):
    m,t,model=load(base,arm);before=proc_rss_kib('VmRSS');hwm_before=proc_rss_kib('VmHWM')
    x=input_for(t,w,h);assert list(m.input_tensor(model,x).shape[-2:])==[h,w]
    expected=None
    for _ in range(12):
        out=m.prediction(t,model,x,[w,h],'cpu')
        if expected is None:expected=out
        else:assert expected==out
    hwm=proc_rss_kib('VmHWM')
    return dict(process_rss_after_model_load_kib=before,process_highwater_before_input_kib=hwm_before,process_peak_rss_kib=hwm,incremental_peak_over_preinput_highwater_kib=max(0,hwm-hwm_before),calls=12,candidates=len(expected))
def run(base):
    # Measure memory in workers launched BEFORE the parent initializes Torch or models.
    # Linux /proc VmHWM is process-mm highwater, not inherited ru_maxrss.
    memory={}
    for w,h in SHAPES:
        memory[(w,h)]={}
        for k in ('v1','v2'):
            q=subprocess.run([sys.executable,str(Path(__file__).resolve()),str(base),'--worker',k,str(w),str(h)],check=True,capture_output=True,text=True)
            memory[(w,h)][k]=json.loads(q.stdout)
    models={k:load(base,k) for k in ('v1','v2')};out={}
    for w,h in SHAPES:
        ms={k:[] for k in models};expected={}
        t=models['v1'][1];x=input_for(t,w,h)
        for k,(m,t,model) in models.items():assert list(m.input_tensor(model,x).shape[-2:])==[h,w]
        for rep in range(12):
            for k in (('v1','v2') if rep%2==0 else ('v2','v1')):
                m,t,model=models[k];start=time.perf_counter();v=m.prediction(t,model,x,[w,h],'cpu');elapsed=(time.perf_counter()-start)*1000
                if k in expected:assert expected[k]==v
                else:expected[k]=v
                if rep>=2:ms[k].append(elapsed)
        out[f'{w}x{h}']={k:dict(processed_hw=[h,w],timed_calls=len(ms[k]),p50_ms=round(float(np.median(ms[k])),3),p95_ms=round(float(np.percentile(ms[k],95)),3),raw_candidate_count=len(expected[k])) for k in models}
    for w,h in SHAPES:
        for k in ('v1','v2'):out[f'{w}x{h}'][k]['peak_memory']=memory[(w,h)][k]
    return dict(scope='Common-cohort generated-trained model weights, identical generated noise inputs at both native padded resolutions, two CPU threads, two warmup then ten rotated timed calls in same process. Separate fresh child per arm/resolution Linux /proc VmHWM process peak RSS including model/Python/Torch/allocator, not peak only model tensors; excludes file read/hash/scene/identity, not gameplay throughput.',results=out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('private_root',type=Path);p.add_argument('--worker',nargs=3);q=p.parse_args()
    if q.worker:
        arm,w,h=q.worker;print(json.dumps(rss_worker(q.private_root.resolve(),arm,int(w),int(h))))
    else:print(json.dumps(run(q.private_root.resolve()),indent=2))
