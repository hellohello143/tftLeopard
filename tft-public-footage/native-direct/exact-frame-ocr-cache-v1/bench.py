"""Paired engineering replay; no truth or accuracy score. Only local approved diagnostic stills."""
import argparse,hashlib,json,math,platform,statistics,time
from pathlib import Path
from io import BytesIO
from PIL import Image
from frame_reader import paired

def run(request,root,repeats):
    scope='previously_reviewed_retained_private_diagnostic_only'
    d=json.loads(request.read_bytes())
    if d.get('scope')!=scope or repeats<2:raise ValueError('retained-only scope and repeat count required')
    ims=[];seen=set()
    for r in d['rows']:
        f=(root/r['file']).resolve()
        if not f.is_relative_to(root.resolve()) or r['source_scope']!=scope:raise ValueError('source scope or path')
        raw=f.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=r['source_sha256'] or r['source_sha256'] in seen:raise ValueError('source digest invalid/duplicate')
        with Image.open(BytesIO(raw)) as im:
            if im.size!=(640,360) or getattr(im,'n_frames',1)!=1:raise ValueError('expected 640x360 still')
            ims.append(im.convert('RGB'))
        seen.add(r['source_sha256'])
    if not ims:raise ValueError('no diagnostic images')
    funcs=paired();refs=[];ref_counts=[];ref_hits=[];times=[[],[]];strata=[{False:[],True:[]} for _ in funcs];count=[dict(logical_reads=0,executed_reads=0,hits=0,bypasses=0) for _ in funcs]
    def sig(v):return {k:v[k] for k in v if k!='elapsed_ms'}
    for im in ims:
        a,x=funcs[0](im);b,y=funcs[1](im)
        if sig(a)!=sig(b) or x.logical_reads!=y.logical_reads or y.executed_reads+y.hits!=y.logical_reads:raise RuntimeError('warm parity mismatch')
        refs.append(sig(a));ref_counts.append(x.logical_reads);ref_hits.append(y.hits)
    for j in range(repeats):
        for i,im in enumerate(ims):
            for arm in ((i+j)%2,1-(i+j)%2):
                t=time.perf_counter_ns();z,stats=funcs[arm](im);dt=(time.perf_counter_ns()-t)*1e-6
                if sig(z)!=refs[i] or stats.logical_reads!=ref_counts[i] or stats.executed_reads+stats.hits!=stats.logical_reads or (arm==1 and stats.hits!=ref_hits[i]):raise RuntimeError('timed output/read-count parity mismatch')
                times[arm].append(dt);strata[arm][bool(ref_hits[i])].append(dt)
                for k in count[arm]:count[arm][k]+=getattr(stats,k)
    def metrics(i):
        a=times[i];return dict(n=len(a),p50_ms=round(statistics.median(a),3),p95_nearest_rank_ms=round(sorted(a)[math.ceil(.95*len(a))-1],3),**count[i])
    def timing(a):
        if not a:return None
        return dict(n=len(a),p50_ms=round(statistics.median(a),3),p95_nearest_rank_ms=round(sorted(a)[math.ceil(.95*len(a))-1],3))
    groups={key:dict(source_count=sum(bool(h)==affected for h in ref_hits),baseline=timing(strata[0][affected]),candidate=timing(strata[1][affected])) for key,affected in [('confirmed_exact_repeats',True),('no_exact_repeats',False)]}
    return dict(repetition_strata=groups,scope='previously reviewed retained diagnostic engineering only; no labels/accuracy/qualifying benchmark',native_size=[640,360],source_count=len(ims),creator_group_count=len({r['group_key'] for r in d['rows']}),repeats_per_source_per_arm=repeats,exact_nested_nontiming_record_parity=True,logical_read_count_parity=True,order='interleaved alternating',warm_cpu_full_frame_excluding_decode=True,baseline=metrics(0),candidate=metrics(1),python=platform.python_version(),numpy=__import__('numpy').__version__,architecture=platform.machine(),qualified=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('request',type=Path);p.add_argument('source_root',type=Path);p.add_argument('--repeats',type=int,default=6);a=p.parse_args();print(json.dumps(run(a.request,a.source_root,a.repeats),indent=2))
