"""Three-arm balanced parity/timing, only on explicitly approved retained diagnostic stills."""
import argparse,hashlib,itertools,json,math,platform,statistics,time
from pathlib import Path
from io import BytesIO
from PIL import Image
from recovery_reader import trio

ARMS=('uncached','all_frame','recovery_only')
def run(request,root,repeats):
    scope='previously_reviewed_retained_private_diagnostic_only'
    d=json.loads(request.read_bytes())
    if d.get('scope')!=scope or repeats<6 or repeats%6:raise ValueError('retained-only scope and multiples of six repeats required')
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
    funcs=trio();refs=[];ref_counts=[];refs_hits=[];recovery_invoked=[];times=[[],[],[]];strata=[{False:[],True:[]} for _ in funcs];recovery_strata=[{False:[],True:[]} for _ in funcs];counts=[dict(logical_reads=0,executed_reads=0,hits=0,bypasses=0) for _ in funcs]
    def sig(v):return {k:v[k] for k in v if k!='elapsed_ms'}
    for im in ims:
        attempts=[fn(im) for fn in funcs];z,base=attempts[0];ref=sig(z);recover=bool(z.get('dim_exposure_audit',{}).get('attempted'))
        for arm,(out,stats) in enumerate(attempts):
            if sig(out)!=ref or stats.logical_reads!=base.logical_reads or stats.executed_reads+stats.hits!=stats.logical_reads:raise RuntimeError('warm parity mismatch')
            if arm==2 and not recover and stats.hits!=0:raise RuntimeError('unexpected no-recovery cache hits')
        refs.append(ref);ref_counts.append(base.logical_reads);refs_hits.append([a[1].hits for a in attempts]);recovery_invoked.append(recover)
    orders=list(itertools.permutations(range(3)))
    for j in range(repeats):
        for i,im in enumerate(ims):
            for arm in orders[(i+j)%6]:
                t=time.perf_counter_ns();z,stats=funcs[arm](im);dt=(time.perf_counter_ns()-t)*1e-6
                if sig(z)!=refs[i] or stats.logical_reads!=ref_counts[i] or stats.executed_reads+stats.hits!=stats.logical_reads or stats.hits!=refs_hits[i][arm]:raise RuntimeError('timed full output/read parity mismatch')
                times[arm].append(dt);strata[arm][bool(refs_hits[i][1])].append(dt);recovery_strata[arm][recovery_invoked[i]].append(dt)
                for k in counts[arm]:counts[arm][k]+=getattr(stats,k)
    def stats(a):
        if not a:return None
        return dict(n=len(a),p50_ms=round(statistics.median(a),3),p95_nearest_rank_ms=round(sorted(a)[math.ceil(.95*len(a))-1],3))
    def groups(keys,labels,data):
        return {label:dict(source_count=sum(key==value for key in keys),arms={k:stats(data[i][value]) for i,k in enumerate(ARMS)}) for value,label in labels}
    counts_by_hits={k:sum(h[i]>0 for h in refs_hits) for i,k in enumerate(ARMS)}
    return dict(scope='previously reviewed retained diagnostic engineering only; no labels/accuracy/qualifying benchmark',native_size=[640,360],source_count=len(ims),creator_group_count=len({r['group_key'] for r in d['rows']}),repeats_per_source_per_arm=repeats,exact_nested_nontiming_record_parity=True,logical_read_count_parity=True,order='all six permutations, balanced per source',warm_cpu_full_frame_excluding_decode=True,overall={k:dict(**stats(times[i]),**counts[i]) for i,k in enumerate(ARMS)},sources_with_cache_hits=counts_by_hits,by_all_frame_repetition=groups([bool(h[1]) for h in refs_hits],[(True,'exact_repeats'),(False,'no_exact_repeats')],strata),by_existing_recovery=groups(recovery_invoked,[(True,'recovery_invoked'),(False,'recovery_not_invoked')],recovery_strata),python=platform.python_version(),numpy=__import__('numpy').__version__,architecture=platform.machine(),qualified=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('request',type=Path);p.add_argument('source_root',type=Path);p.add_argument('--repeats',type=int,default=6);a=p.parse_args();print(json.dumps(run(a.request,a.source_root,a.repeats),indent=2))
