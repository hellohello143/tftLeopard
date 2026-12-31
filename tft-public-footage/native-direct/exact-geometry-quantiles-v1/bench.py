"""Diagnostic software-parity replay on caller-authorized private native 720p stills.
Outputs aggregate only. Not a new-source benchmark or accuracy evaluation."""
import argparse,hashlib,json,math,platform,statistics,time
from pathlib import Path
from PIL import Image
from worker import paired

def run(request,root,repeats):
    raw=request.read_bytes();d=json.loads(raw);scope='previously_reviewed_retained_private_diagnostic_only'
    if d.get('scope')!=scope or repeats<2: raise ValueError('retained-only request or repetitions invalid')
    ims=[];seen=set()
    for r in d['rows']:
        f=(root/r['file']).resolve()
        if not f.is_relative_to(root.resolve()) or r['source_scope']!=scope:raise ValueError('invalid local diagnostic source')
        data=f.read_bytes()
        if hashlib.sha256(data).hexdigest()!=r['source_sha256'] or r['source_sha256'] in seen:raise ValueError('source hash mismatch/duplicate')
        from io import BytesIO
        with Image.open(BytesIO(data)) as im:
            if im.size!=(1280,720) or getattr(im,'n_frames',1)!=1:raise ValueError('expected 720p still')
            ims.append(im.convert('RGB'))
        seen.add(r['source_sha256'])
    if not ims:raise ValueError('no sources')
    fns=paired(); times=[[],[]]; refs=[]
    def sig(z):return {k:v for k,v in z.items() if k not in ('elapsed_ms','phase_ms')}
    for im in ims:
        ref=sig(fns[0](im))
        if sig(fns[1](im))!=ref:raise RuntimeError('warm replay mismatch')
        refs.append(ref)
    for j in range(repeats):
        for i,im in enumerate(ims):
            for arm in [(i+j)%2,1-(i+j)%2]:
                t=time.perf_counter_ns();z=fns[arm](im);dt=(time.perf_counter_ns()-t)*1e-6
                if sig(z)!=refs[i]:raise RuntimeError('timed replay mismatch')
                times[arm].append(dt)
    def stats(a):return dict(n=len(a),p50_ms=round(statistics.median(a),3),p95_nearest_rank_ms=round(sorted(a)[math.ceil(.95*len(a))-1],3))
    return dict(scope='retained development engineering only; no truth read, model tuning, source acquisition or qualifying accuracy claim',distinct_source_count=len(ims),creator_groups=len({r['group_key'] for r in d['rows']}),repetitions_per_source_per_arm=repeats,exact_nontiming_record_parity=True,order='interleaved, balanced, alternating by frame and repetition',warm_full_frame_cpu_excluding_disk_decode=True,baseline=stats(times[0]),candidate=stats(times[1]),numpy_version=__import__('numpy').__version__,python=platform.python_version(),architecture=platform.machine(),qualified=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('request',type=Path);p.add_argument('source_root',type=Path);p.add_argument('--repeats',type=int,default=24);a=p.parse_args();print(json.dumps(run(a.request,a.source_root,a.repeats),indent=2))
