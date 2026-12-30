"""Replay a separately frozen source-native 640 experiment after two reviews.
Reads no unrelated files, verifies exact source hashes, stores predictions only
in the operator-selected private file, and exports de-identified aggregates.
The comparison is V3.7 fed bilinearly rescaled 640 pixels, not native 1280.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
from PIL import Image
import numpy as np

import lowres_source_predictor as native640
from compact_pp_worker import configure_dedicated_worker
from stage_crosscheck_predictor import predict as v36
P=Path(__file__).resolve().parent
PIN='84ee38e415e4c6bf6309a8086f0e40eb587c13d7098f776ff57b84c9e6f1813e'
COMPACT='dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path,help='JSON rows: file, source_sha256, source_group');p.add_argument('rater1',type=Path);p.add_argument('rater2',type=Path);p.add_argument('private_predictions',type=Path);p.add_argument('aggregate',type=Path);a=p.parse_args()
    assert sha(P/'lowres_source_predictor.py')==PIN and sha(P/'compact_pp_worker.py')==COMPACT
    assert sha(P/'stage_crosscheck_predictor.py')=='e9ea3e4236ffbb1870a32843a1f5a4aeab123390167c6b232f70926a80065dd2'
    hashes=[sha(x) for x in (a.manifest,a.rater1,a.rater2)]
    assert hashes==['6e863e7678d667a2684aaaa03a2dd43706fe99093a31b51e05ba03a0a1aee032','30a24ebccda4b6d5dc3778d5a49c132efab1c4673fd732247429083b60f7fcd7','004ea9166f3bc82a103301a8fce77988202d06ac0d3a0996090e3732cf8cd116']
    def review(p):
        out={}
        for r in json.loads(p.read_text())['rows']:
            for f,k in zip(native640.FIELDS,('stage','level','gold')):
                key=(r['source_sha256'],f);assert key not in out
                out[key]=('readable' if r[k+'_visible'] else 'hidden',r[k])
        return out
    r1,r2=review(a.rater1),review(a.rater2);assert r1==r2 and len(r1)==39
    rows=json.loads(a.manifest.read_text());images={};groups={};creators={}
    for r in rows:
        f=(a.manifest.parent/r['source_file']).resolve();h=r['source_sha256'];assert sha(f)==h and h not in images
        with Image.open(f) as im:assert im.size==(640,360);images[h]=im.convert('RGB')
        groups[h]=r['source_group'];creators[h]=r['creator']
    keys={(h,f) for h in images for f in native640.FIELDS};assert keys==set(r1)
    configure_dedicated_worker();fns={'v37_bilinear_rescale':lambda i:v36(i.resize((1280,720),Image.Resampling.BILINEAR)),'native640_source_v2':native640.predict}
    pins={'v37_bilinear_rescale':COMPACT,'native640_source_v2':PIN}
    def signature(k,z):
        return {f:dict(value=q['value'],roi=q['roi'] if k=='native640_source_v2' or q['roi'] is None else native640.original_box(q['roi']),attempts=len(q['attempts'])) for f,q in z['fields'].items()}
    runs={k:dict(model_sha256=pins[k],predictions={h:signature(k,fn(im)) for h,im in images.items()}) for k,fn in fns.items()};times={k:[] for k in fns}
    for cycle in range(6):
        for j,(h,im) in enumerate(images.items()):
            for k in list(fns)[::-1] if (j+cycle)%2 else fns:
                st=time.perf_counter_ns();r=fns[k](im);ms=(time.perf_counter_ns()-st)/1e6;assert signature(k,r)==runs[k]['predictions'][h];times[k].append(ms)
    for k,tt in times.items():runs[k]['latency_ms']={'n':len(tt),'p50':round(float(np.median(tt)),3),'p95_nearest_rank':round(sorted(tt)[math.ceil(.95*len(tt))-1],3)}
    with a.private_predictions.open('x') as f:json.dump(dict(runs=runs),f,indent=2)
    os.chmod(a.private_predictions,0o600);assert hashes==[sha(x) for x in (a.manifest,a.rater1,a.rater2)]
    anonym={n:'creator_'+str(i+1) for i,n in enumerate(sorted(set(creators.values())))}
    models={}
    for k,run in runs.items():
        overall=collections.Counter();by=collections.defaultdict(collections.Counter);by_creator=collections.defaultdict(collections.Counter);by_cf=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
        for (h,f),(vis,g) in r1.items():
            v=run['predictions'][h][f]['value'];q=('abstain' if v is None else 'correct' if v==g else 'wrong') if vis=='readable' else ('hidden_withheld' if v is None else 'hidden_false')
            c=anonym[creators[h]];overall[q]+=1;by[f][q]+=1;by_creator[c][q]+=1;by_cf[c][f][q]+=1
        models[k]=dict(model_sha256=run['model_sha256'],counts=dict(overall),by_field={f:dict(v) for f,v in by.items()},by_creator={c:dict(v) for c,v in by_creator.items()},by_creator_field={c:{f:dict(v) for f,v in zz.items()} for c,zz in by_cf.items()},timing_ms=run['latency_ms'])
    z=dict(prediction_sha256=sha(a.private_predictions),reviewer_sha256=hashes[1:],reviewed=39,agreed=39,excluded=0,models=models,creator_size={anonym[c]:n for c,n in collections.Counter(creators.values()).items()},unique_vod_groups=len(set(groups.values())))
    z.update(scope='Actual 640x360 public static preview rasters; same-size source mode only. Two manual-agent source-bound reviewers before inference. Non-independent within creator and possible match clusters. Candidate-only claims, no exact capture patch verified. Repeated warm full-frame CPU timing excludes decode; not a representative promotion gate.',source_count=len(images),creator_or_source_group_count=len(set(creators.values())),source_group_size_histogram=dict(collections.Counter(collections.Counter(groups.values()).values())),accuracy_gate=False,viewport=[640,360],manifest_sha256=hashes[0]);
    with a.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
