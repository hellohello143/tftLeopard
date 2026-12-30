"""Pinned 1280×720 V3.5/V3.6/V3.7 prospective replay of two sealed cohorts.
Dedicated spawned one-policy worker for compact and fixed-width OCR. Never
search or reload unrelated historical holdouts. Full-frame timing in worker.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,math,multiprocessing as mp,os,time
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent
PINS={'roi_panel_guarded_predictor.py':'7c4c4130bfd294b0ff07f244c0dd5409fb04f71df93963cd362dee36313ff046','stage_crosscheck_predictor.py':'e9ea3e4236ffbb1870a32843a1f5a4aeab123390167c6b232f70926a80065dd2','compact_pp_worker.py':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca'}
CONSENSUS=['308400582ae48dbd7ead52f3b28ba59d5359377b9784772a042494be1a505a04','9b5d1ddc0828b07d31a134295ad8018c466b6cddc8dbb4cd8637548c3250969f']
F=('phase.round_raw','lobby.level','economy.gold')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def worker(conn,mode,files):
    import roi_panel_guarded_predictor as v35,stage_crosscheck_predictor as v36
    from compact_pp_worker import configure_dedicated_worker
    fn=v35.predict if mode=='v35' else v36.predict if mode=='v36' else configure_dedicated_worker();images={}
    for h,p in files.items():
        p=Path(p);assert sha(p)==h
        with Image.open(p) as im:assert im.size==(1280,720);images[h]=im.convert('RGB')
    conn.send(True)
    while True:
        h=conn.recv()
        if h is None:break
        t=time.perf_counter_ns();z=fn(images[h]);ms=(time.perf_counter_ns()-t)/1e6
        signature={'fields':{f:{'value':r['value'],'roi':r['roi'],'reason':r['reason'],'attempts':r['attempts']} for f,r in z['fields'].items()},'panel_eligible':z.get('panel_eligible')};conn.send((signature,ms))
    conn.close()
def timing(v):return {'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(sorted(v)[math.ceil(.95*len(v))-1],3)}
def main():
    a=argparse.ArgumentParser();a.add_argument('extra3',type=Path);a.add_argument('phoenix3',type=Path);a.add_argument('private',type=Path);a.add_argument('aggregate',type=Path);args=a.parse_args()
    assert all(sha(P/n)==h for n,h in PINS.items());paths=[args.extra3,args.phoenix3];assert [sha(x) for x in paths]==CONSENSUS
    files={};refs={};cohort={};creators={};scene={}
    for i,pa in enumerate(paths):
        rr=json.loads(pa.read_text())['rows'];assert len(rr)==3
        for j,r in enumerate(rr):
            h=r['source_sha256'];f=pa.parent.parent/r.get('source_dir',pa.parent.name)/r['source_file'];assert h not in files and sha(f)==h;files[h]=str(f.resolve());cohort[h]='extra3' if i==0 else 'phoenix3';creators[h]=['creator_a','creator_b','creator_c'][j] if i==0 else 'creator_d';refs[h]={F[0]:('readable',r['stage']),F[1]:('hidden' if r['own_level'] is None else 'readable',r['own_level']),F[2]:('hidden' if r['own_gold'] is None else 'readable',r['own_gold'])};scene[h]=('scout_hidden_own_economy' if i==0 else 'armory_hidden_own_economy') if r['own_level'] is None else 'own_numeric_visible'
    assert collections.Counter(v[0] for row in refs.values() for v in row.values())=={'readable':14,'hidden':4}
    ctx=mp.get_context('spawn');pool={};runs={};times=collections.defaultdict(list)
    try:
        for mode in ('v35','v36','v37'):
            a,b=ctx.Pipe();proc=ctx.Process(target=worker,args=(b,mode,files));proc.start();b.close();assert a.recv();pool[mode]=(proc,a)
        def call(k,h):pipe=pool[k][1];pipe.send(h);return pipe.recv()
        for k in pool:runs[k]={h:call(k,h)[0] for h in files}
        for cycle in range(10):
            for j,h in enumerate(files):
                order=list(pool);off=(j+cycle)%len(order);order=order[off:]+order[:off]
                for k in order:
                    v,ms=call(k,h);assert v==runs[k][h];times[k,'all'].append(ms);times[k,cohort[h]].append(ms);times[k,scene[h]].append(ms)
    finally:
        for proc,pipe in pool.values():
            try:pipe.send(None)
            except (EOFError,BrokenPipeError):pass
            proc.join(10);pipe.close()
            if proc.is_alive():proc.terminate();proc.join()
    with args.private.open('x') as f:json.dump(dict(runs=runs,code_pins=PINS,consensus_sha256=CONSENSUS),f,indent=2)
    os.chmod(args.private,0o600);assert [sha(x) for x in paths]==CONSENSUS
    out={}
    for k,run in runs.items():
        total=collections.Counter();byfield=collections.defaultdict(collections.Counter);bycohort=collections.defaultdict(collections.Counter);bycreator=collections.defaultdict(collections.Counter);byvisibility=collections.defaultdict(collections.Counter);attempts=collections.Counter()
        for h,labels in refs.items():
            attempts['shop_gate_eligible' if run[h]['panel_eligible'] else 'shop_gate_ineligible']+=1
            for f,(s,gt) in labels.items():
                z=run[h]['fields'][f];v=z['value'];state=('correct' if v==gt else 'abstain' if v is None else 'wrong') if s=='readable' else ('hidden_withheld' if v is None else 'hidden_false')
                total[state]+=1;byfield[f][state]+=1;bycohort[cohort[h]][state]+=1;bycreator[creators[h]][state]+=1;byvisibility[scene[h]][state]+=1;attempts[f+'_attempted_regions']+=sum(bool(q.get('attempted')) for q in z['attempts'])
        out[k]=dict(counts=dict(total),by_field={n:dict(v) for n,v in byfield.items()},by_cohort={n:dict(v) for n,v in bycohort.items()},by_creator={n:dict(v) for n,v in bycreator.items()},by_visibility_case={n:dict(v) for n,v in byvisibility.items()},attempts_first_call=dict(attempts),warm_full_frame_ms={n:timing(v) for (q,n),v in times.items() if q==k})
    z=dict(scope='Six newly released actual 1280x720 published static previews after all tested code froze. Two dual manual-agent-referenced three-source cohorts, six VODs, four creator groups, Phoenixaa three distinct VODs from same creator. Capture-native/patch/timeline not established. Both scout and item-armory chooser intentionally hidden own economy; no Tactician label or tooltip total treated as own. Per-worker warmed decoded full-frame timing ten calls/source/policy (60 each); no file decode/IPC. No prior heldout replay or retuning, no 95% gate.',consensus_sha256=CONSENSUS,code_pins=PINS,prediction_sha256=sha(args.private),source_count=6,unique_vod_groups=6,creator_count=4,creator_sizes=dict(collections.Counter(creators.values())),visible_fields=14,hidden_fields=4,models=out,accuracy_gate=False)
    with args.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
