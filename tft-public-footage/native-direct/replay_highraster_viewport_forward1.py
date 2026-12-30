"""One explicitly authorized real 2560×1440 source from a multi-source consensus.
Only pinned selected row loaded; no other source path inspected or model run.
Same frozen stage-track backend in both viewport routing policies.
"""
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
import numpy as np
from PIL import Image
import native720_viewport_router as old
import native720_viewport_exact as exact
import native720_stage_track_fallback as track
P=Path(__file__).resolve().parent
PINS={'native720_viewport_exact.py':'82048529bd00088d89ff357888af6f6b03ce31d8f495ccec53ce28bee7368c9e','native720_viewport_router.py':'b311f2d5b75c03c24862f45cca034322231c60e0621b3ba5963d7f24a7ccfe05','native720_stage_track_fallback.py':'09779cf1f2018b0ec8c2fd01988f7bfd5c4d941344ead069f1b2501a185ee71c','native720_exact_speed.py':'9b4c708bf49593e17ca3abad2c24fa3d2efdebbb9ff124dfeecbc3b60e53f20d','compact_pp_worker.py':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca'}
CONSENSUS='6881f513b5b525e6f6f22f13b38d9008468a7f3f633e91b01ef42945b012a783';SOURCE='d80d7ccdb3cf78683034cbaaa16d4aa2669421a26a6614f7fd7596a5f994ca89';F=old.F

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sig(z):return{k:v for k,v in z.items() if k!='elapsed_ms'}
def stat(v):return dict(n=len(v),p50=round(float(np.median(v)),3),p95_nearest_rank=round(sorted(v)[math.ceil(.95*len(v))-1],3))
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('consensus',type=Path);p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);a=p.parse_args();assert all(sha(P/n)==v for n,v in PINS.items());assert sha(a.source)==SOURCE and sha(a.consensus)==CONSENSUS
    rows=json.loads(a.consensus.read_text());r=next(x for x in rows if x['source_sha256']==SOURCE);assert r['native_size']==[2560,1440] and r['viewport']==[0,0,2560,1440];h=r['hud'];second=r['luna_independent'];assert all(h[k]==second[k] for k in ('stage','level','gold'));assert h['level'] is None and 'webcam obscures' in h['level_visibility'];ref={F[0]:('readable',h['stage']),F[1]:('hidden',None),F[2]:('readable',h['gold'])}
    with Image.open(a.source) as im:assert im.size==(2560,1440);im=im.convert('RGB')
    # Both automatic and independently declared full viewport decisions are
    # audited. Use auto as primary only if it found the exact reference viewport.
    auto_old=old.route(im);auto_new=exact.route(im);decl_old=old.route(im,r['viewport']);decl_new=exact.route(im,r['viewport']);assert decl_old==decl_new
    auto_matches=auto_old==auto_new and auto_old['eligible'] and auto_old['source_viewport_xyxy']==r['viewport'];d=None if auto_matches else r['viewport'];routing_basis='automatic_full_source_raster' if d is None else 'independently_declared_full_viewport_auto_not_exact'
    exact.configure();fns={'viewport_v2':lambda i:old.predict_with(i,track.predict,d),'viewport_exact':lambda i:exact.predict(i,d)};routes={'viewport_v2':lambda i:old.route(i,d),'viewport_exact':lambda i:exact.route(i,d)}
    runs={k:sig(fn(im)) for k,fn in fns.items()};times=collections.defaultdict(list);expected_route={k:runs[k]['source_route'] for k in fns};audit=dict(automatic_route_exact=auto_old==auto_new,automatic_matches_independent_viewport=auto_matches,declared_route_exact=decl_old==decl_new,whole_output_exact=runs['viewport_v2']==runs['viewport_exact'],field_output_exact=sum(runs['viewport_v2']['fields'][f]==runs['viewport_exact']['fields'][f] for f in F))
    for cycle in range(20):
        for k in list(fns)[::-1] if cycle%2 else fns:
            t=time.perf_counter_ns();z=fns[k](im);times[k,'full'].append((time.perf_counter_ns()-t)/1e6);assert sig(z)==runs[k]
    for cycle in range(50):
        for k in list(routes)[::-1] if cycle%2 else routes:
            t=time.perf_counter_ns();z=routes[k](im);times[k,'route'].append((time.perf_counter_ns()-t)/1e6);assert z==expected_route[k]
    with a.private.open('x') as f:json.dump(dict(outputs=runs,source_sha256=SOURCE,consensus_sha256=CONSENSUS,code_pins=PINS,routing_basis=routing_basis),f,indent=2)
    os.chmod(a.private,0o600);assert sha(a.consensus)==CONSENSUS and sha(a.source)==SOURCE;models={}
    for k,run in runs.items():
        c=collections.Counter();by={}
        for f,(vis,gt) in ref.items():
            v=run['fields'][f]['value'];q=('correct' if v==gt else 'abstain' if v is None else 'wrong') if vis=='readable' else ('hidden_withheld' if v is None else 'hidden_false');c[q]+=1;by[f]={q:1}
        models[k]=dict(counts=dict(c),by_field=by,route_reason=run['source_route']['reason'],warm_full_frame_ms=stat(times[k,'full']),warm_route_only_ms=stat(times[k,'route']))
    z=dict(scope='One genuinely published 2560x1440 public static preview, selected explicitly from multi-source consensus by exact source hash. Two independent source-only manual-agent reviews stage and gold visible, own level hidden by webcam; board capacity and avatar badge are not own level. Original source viewport reviewed full raster; automatic route verified against declared geometry. Both compare same frozen stage-track backend. Twenty paired warm decoded full-frame calls per policy and fifty route-only calls; repeated one source, not representative. No other images in consensus loaded, no earlier holdout rerun or tuning.',source_size=[2560,1440],source_count=1,creator_count=1,source_sha256=SOURCE,consensus_sha256=CONSENSUS,code_pins=PINS,prediction_sha256=sha(a.private),visible_fields=2,hidden_fields=1,routing_basis=routing_basis,audit=audit,models=models,accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
