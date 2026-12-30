"""Numerical and complete output parity on generated edge fixtures and private images."""
from __future__ import annotations
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from backend import P,F,load_backend,load_v2
sys.path.insert(0,str(F));from evaluate import E,A,load,pct,sha
import optimized_proposals_v2 as prior

def fake():
    for i,(w,h) in enumerate(((64,32),(128,96),(287,161),(640,360))):
        for k in range(3):
            r=np.random.default_rng(500+i*10+k)
            if k==0:arr=r.integers(0,255,(h,w,3),dtype=np.uint8)
            elif k==1:
                # Every pixel around the original strict mean threshold, with
                # channel means changing in exact thirds.
                arr=r.integers(84,93,(h,w,3),dtype=np.uint8)
            else: arr=np.pad(r.integers(20,155,(h//2,w,3),dtype=np.uint8),((0,h-h//2),(0,0),(0,0)),mode='reflect')
            im=Image.fromarray(arr);d=ImageDraw.Draw(im)
            for j in range(20):
                x=int(r.integers(0,w-8));y=int(r.integers(0,h-4));d.rectangle([x,y,min(w-1,x+int(r.integers(6,40))),min(h-1,y+int(r.integers(1,6)))],fill=(45,131,64) if j%2 else (160,32,44))
            yield np.asarray(im)

def run(region,parts,out,rep):
    old=prior;m1=load_backend(region);m2=load_v2(region,parts);model,cut=load(E/'v2/weights.npz')
    gcount=0;gframes=0
    def cmp(rgb):
        ref,b=old.get_candidates(rgb)
        for mod in (m1,m2):
            f,bb=mod.get_candidates(rgb)
            if b!=bb or not np.array_equal(ref,f):
                inds=np.argwhere(ref!=f)
                raise AssertionError(f"matrix mismatch: {len(b)} candidates, first indices {inds[:5].tolist()}, maximum abs {float(np.abs(ref-f).max())}")
        return len(b)
    for arr in fake():gcount+=cmp(arr);gframes+=1
    sets={}
    for file,key in [('PRIVATE-body-item-sprint-firstreview-frozen.json','development18'),('PRIVATE-penguin-dev-body-geometry-frozen.json','penguin_dev5'),('PRIVATE-ggfactory-body-geometry-frozen.json','ggfactory4')]:
        d=json.loads((A/file).read_text());rows=d if isinstance(d,list) else d['rows'];sets[key]=[((A/'private' if key=='development18' else A)/v['source_file'],v['source_sha256']) for v in rows]
    d=json.loads((F/'private/fresh-4-selection.json').read_text());sets['fresh_previous4']=[(A/'private'/v['file'],v['sha256']) for v in d['rows']]
    s=E/'scale-stable-marker/private';d=json.loads((s/'boxbox-reference.json').read_text());sets['boxbox2']=[(E.parent.parent/v['file'],v['source_sha256']) for v in d['rows']]
    d=json.loads((s/'new-korea-blind.json').read_text());sets['korea2']=[(E.parent.parent/v['file'],v['source_sha256']) for v in d['fresh_Korean_partial_positives']]
    d=json.loads((E/'health-rail-v1/private/keane-manual-frozen.json').read_text());sets['keane2']=[(E.parent.parent/v['file'],v['source_sha256']) for v in d['rows']]
    result={};seen=set()
    for n,rows in sets.items():
        arms={'numpy':old,'region_native':m1,'native_v2':m2};times={k:[] for k in arms};cpus={k:[] for k in arms};comps=0;outs=0
        for fi,(path,digest) in enumerate(rows):
            assert sha(path)==digest and digest not in seen;seen.add(digest)
            with Image.open(path) as im:arr=np.asarray(im.convert('RGB'))
            comps+=cmp(arr)
            def detect(mod):
                with Image.open(path) as im:
                    return mod.detect_hybrid(np.asarray(im.convert('RGB')),model,cut)
            expected=detect(old);assert detect(m1)==expected and detect(m2)==expected;outs+=len(expected)
            for i in range(rep):
                order=list(arms);shift=(i+fi)%3;order=order[shift:]+order[:shift]
                for name in order:
                    st=time.perf_counter_ns();cpu=time.process_time_ns();got=detect(arms[name]);wm=(time.perf_counter_ns()-st)/1e6;cm=(time.process_time_ns()-cpu)/1e6
                    assert expected==got;times[name].append(wm);cpus[name].append(cm)
        result[n]={'frames':len(rows),'components':comps,'output_proposals':outs,'exact_feature_matrix_frames':len(rows),'exact_output_frames':len(rows),
            'timings':{name:{'warmed_calls':len(v),'p50_ms':pct(v,.5),'p95_ms':pct(v,.95),'cpu_p50_ms':pct(cpus[name],.5),'cpu_p95_ms':pct(cpus[name],.95)} for name,v in times.items()}}
    item={'scope':'Distinct private stills, exact references are original frozen NumPy marker features and detection, not accuracy labels. No model or geometry changes. All frames have bit-identical complete feature matrices and equal complete candidate dictionaries across three arms and repeated runs. Timings alternate all three arms, decoded file to proposal output, model load excluded, shared CPU. Small per-source percentiles unstable. No identity, game-state or full HUD claim.',
         'source_sha256':sha(P/'marker_parts.c'),'weight_sha256':sha(E/'v2/weights.npz'),'synthetic_cases':gframes,'synthetic_components':gcount,'repeat':rep,'cohorts':result}
    out.write_text(json.dumps(item,indent=2)+'\n');print(json.dumps({n:[d['frames'],d['components'],d['output_proposals'],[round(d['timings'][x]['p95_ms'],1) for x in ('numpy','region_native','native_v2')]] for n,d in result.items()}))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('region','parts','out'):p.add_argument('--'+k,required=True,type=Path)
    p.add_argument('--repeat',type=int,default=4);a=p.parse_args();run(a.region,a.parts,a.out,a.repeat)
