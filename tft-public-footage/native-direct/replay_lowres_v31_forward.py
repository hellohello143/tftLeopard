"""Evaluate V2 and frozen V3.1 on a supplied sealed source list and reviewers.
No alternate or earlier cohorts are searched. One explicitly unsupported
windowed/shifted source may be reported separately (not dropped from total).
All source coordinates remain in exact input pixels; aggregate only public.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
import numpy as np
from PIL import Image
import lowres_source_predictor as v2,lowres_source_v31 as v31
P=Path(__file__).resolve().parent
PINS={'v2':'84ee38e415e4c6bf6309a8086f0e40eb587c13d7098f776ff57b84c9e6f1813e','v3':'45ec51262287ef4c0649637983837b9ea981d8e8955ab472e96d9ad772c8b0c5','v31':'7a12bff724deded1c3662b5a3d5c828ae77839d55af3187d9c4aea789c6c5234','compact':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def review(p):
    z=json.loads(p.read_text());rows=z['rows'] if isinstance(z,dict) else z;out={}
    for r in rows:
        for f,k in zip(v2.FIELDS,('stage','level','gold')):
            key=(r['source_sha256'],f);assert key not in out
            out[key]=('readable' if r[k+'_visible'] else 'hidden',r[k])
    return out

def main():
    a=argparse.ArgumentParser();a.add_argument('consensus',type=Path);a.add_argument('root_review',type=Path);a.add_argument('private',type=Path);a.add_argument('aggregate',type=Path);a.add_argument('--consensus-sha',required=True);a.add_argument('--root-review-sha',required=True);a.add_argument('--windowed-source-sha',required=True);args=a.parse_args()
    for k,n in [('v2','lowres_source_predictor.py'),('v3','lowres_source_v3.py'),('v31','lowres_source_v31.py'),('compact','compact_pp_worker.py')]:assert sha(P/n)==PINS[k]
    hs=[sha(p) for p in (args.consensus,args.root_review)];assert hs==[args.consensus_sha,args.root_review_sha];r1,r2=review(args.consensus),review(args.root_review);assert r1==r2 and len(r1)==24
    z=json.loads(args.consensus.read_text());rows=z['rows'] if isinstance(z,dict) else z;images={};creator={};group={}
    for r in rows:
        n=r['file'];h=r['source_sha256'];f=(args.consensus.parent.parent/n).resolve();assert sha(f)==h and h not in images
        with Image.open(f) as im:assert im.size==(640,360);images[h]=im.convert('RGB')
        creator[h]=r['creator'];group[h]=r['file']
    assert len(images)==8 and args.windowed_source_sha in images and set(r1)=={(h,f) for h in images for f in v2.FIELDS}
    v31.configure();fns={'v2':v2.predict,'v31':v31.predict};runs={};times=collections.defaultdict(list)
    def sign(r):return {f:dict(value=x['value'],roi=x['roi'],attempts=len(x['attempts'])) for f,x in r['fields'].items()}
    for k,fn in fns.items():runs[k]={h:sign(fn(im)) for h,im in images.items()}
    for cycle in range(6):
        for j,(h,im) in enumerate(images.items()):
            for k in list(fns)[::-1] if (j+cycle)%2 else fns:
                t=time.perf_counter_ns();z=fns[k](im);ms=(time.perf_counter_ns()-t)/1e6;assert sign(z)==runs[k][h];times[k,'all'].append(ms);times[k,'windowed' if h==args.windowed_source_sha else 'ordinary'].append(ms)
    with args.private.open('x') as f:json.dump(dict(predictions=runs,source_sha256_pins=hs,code_pins=PINS),f,indent=2)
    os.chmod(args.private,0o600)
    anonym={n:'creator_'+str(i+1) for i,n in enumerate(sorted(set(creator.values())))};out={}
    def stat(v):return {'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(sorted(v)[math.ceil(.95*len(v))-1],3)}
    for k,run in runs.items():
        by=collections.defaultdict(collections.Counter);cre=collections.defaultdict(collections.Counter);field=collections.defaultdict(collections.Counter)
        for (h,f),(vis,g) in r1.items():
            v=run[h][f]['value'];s=('abstain' if v is None else 'correct' if v==g else 'wrong') if vis=='readable' else ('hidden_withheld' if v is None else 'hidden_false');by['all'][s]+=1;by['windowed' if h==args.windowed_source_sha else 'ordinary'][s]+=1;cre[anonym[creator[h]]][s]+=1;field[f][s]+=1
        out[k]=dict(model_sha256=PINS[k],counts={q:dict(c) for q,c in by.items()},by_field={q:dict(c) for q,c in field.items()},by_creator={q:dict(c) for q,c in cre.items()},warm_full_frame_ms={q:stat(times[k,q]) for q in ('all','ordinary','windowed')})
    assert [sha(p) for p in (args.consensus,args.root_review)]==hs
    z=dict(scope='Eight newly released actual 640×360 static source previews after code freeze, two source-only manual-agent reviewers. Explicit desktop-windowed displaced source reported both within all and separate. Original raster dimensions do not establish capture geometry or patch. No prior 13 holdout reread. Warm decoded full-frame timing, six repeats each; not representative promotion gate.',consensus_manifest_sha256=hs[0],independent_root_review_sha256=hs[1],prediction_sha256=sha(args.private),reviewed=24,agreed=24,source_count=8,creator_count=len(set(creator.values())),creator_sizes={anonym[k]:v for k,v in collections.Counter(creator.values()).items()},vod_group_count=len(set(group.values())),windowed_source_count=1,models=out,accuracy_gate=False)
    with args.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
