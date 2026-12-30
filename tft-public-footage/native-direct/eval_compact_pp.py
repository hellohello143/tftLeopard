"""Compare two isolated, single-policy CPU workers on development/staged inputs.

Never tunes the width from labels. Holds source images in each process.
Every timed call covers a fresh full-frame prediction; IPC is excluded.
"""
from __future__ import annotations
import collections,hashlib,json,math,multiprocessing as mp,os,time
from pathlib import Path
import numpy as np
from PIL import ImageFilter
from eval_stage_crosscheck import datasets,jpeg,hidden_first
P=Path(__file__).resolve().parent;D=P.parents[1]/'tft-vnext-train/modern-hud-qa/private'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def worker(conn,compact):
    import stage_crosscheck_predictor as strict
    from compact_pp_worker import configure_dedicated_worker
    fn=configure_dedicated_worker() if compact else strict.predict
    groups=datasets();images={}
    for name,rows in groups.items():
        for i,(im,rb) in enumerate(rows):
            images[(name,i)]=im
            if name=='live_dev' and rb['status']=='agreed_readable':
                images[('jpeg',i)]=jpeg(im)
                images[('blur',i)]=im.filter(ImageFilter.GaussianBlur(.65))
                images[('erased',i)]=hidden_first(im,rb['rater1_tight_roi_xyxy'])
    conn.send(sorted(images))
    while True:
        task=conn.recv()
        if task is None:break
        st=time.perf_counter_ns();r=fn(images[tuple(task)]);ms=(time.perf_counter_ns()-st)/1e6
        conn.send(({f:z.get('value') for f,z in r['fields'].items()},ms))
    conn.close()
def main():
    assert sha(P/'compact_pp_worker.py')=='dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca'
    assert sha(P/'stage_crosscheck_predictor.py')=='e9ea3e4236ffbb1870a32843a1f5a4aeab123390167c6b232f70926a80065dd2'
    refs={}
    for kind,split,truth in [('live_dev','highres-live-split-freeze.json','highres-live-consensus-reference.json'),('staged','official-staged-split-freeze.json','official-consensus-reference.json')]:
        rr=json.loads((D/split).read_text())['rows'];rr=[r for r in rr if r['partition']=='development'] if kind=='live_dev' else rr
        byhash=collections.defaultdict(dict)
        for z in json.loads((D/truth).read_text())['rows']:byhash[z['source_sha256']][z['field']]=(z['status'],z['reference_value'])
        for i,r in enumerate(rr):refs[kind,i]=byhash[r['source_sha256']]
    ctx=mp.get_context('spawn');pool={}
    try:
        for k in ['v36','v37_compact']:
            a,b=ctx.Pipe();p=ctx.Process(target=worker,args=(b,k!='v36'));p.start();b.close();ids=a.recv();pool[k]=(p,a,ids)
        assert pool['v36'][2]==pool['v37_compact'][2];ids=pool['v36'][2]
        first={};scores=collections.defaultdict(lambda:collections.defaultdict(collections.Counter));deltas=collections.defaultdict(collections.Counter);times=collections.defaultdict(lambda:collections.defaultdict(list))
        def call(k,t):pipe=pool[k][1];pipe.send(t);return pipe.recv()
        def status(v,st,gt):
            if st=='agreed_readable':return 'correct' if v==gt else 'abstain' if v is None else 'wrong'
            if st=='agreed_hidden':return 'hidden_withheld' if v is None else 'hidden_false'
            return 'excluded'
        for ident in ids:
            arm,i=ident;z={k:call(k,ident)[0] for k in pool};first[ident]=z
            ref=refs[ident] if arm in ('live_dev','staged') else {'phase.round_raw':refs['live_dev',i]['phase.round_raw'] if arm!='erased' else ('agreed_hidden',None)}
            for f,(st,g) in ref.items():
                ss={k:status(z[k][f],st,g) for k in pool}
                for k,s in ss.items():scores[arm][k][s]+=1
                deltas[arm][ss['v36']+' -> '+ss['v37_compact']]+=1
        for rep in range(6):
            for j,ident in enumerate(x for x in ids if x[0] in ('live_dev','staged')):
                for k in list(pool)[::-1] if (j+rep)%2 else pool:
                    v,ms=call(k,ident);assert v==first[ident][k];times[ident[0]][k].append(ms)
        def summarize(v):return {'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(sorted(v)[math.ceil(.95*len(v))-1],3)}
        print(json.dumps(dict(scope='Compared isolated same-weight dynamic-width versus existing 320-padded reader under unchanged V3.6 policy. Nine known live-dev and 16 staged images; 24 correlated JPEG, blur and erasure controls score stage only. No new six/three/Emily or sealed Penguin sources. Shape may change numeric predictions. Warm full-frame calls timed inside dedicated CPU worker; IPC, file and video decode excluded.',code_sha256=sha(P/'compact_pp_worker.py'),counts={k:{q:dict(v) for q,v in zz.items()} for k,zz in scores.items()},paired_transitions={k:dict(v) for k,v in deltas.items()},full_frame_ms={k:{q:summarize(v) for q,v in zz.items()} for k,zz in times.items()}),indent=2))
    finally:
        for p,pipe,_ in pool.values():
            try:pipe.send(None)
            except (EOFError,BrokenPipeError):pass
            p.join(10);pipe.close()
            if p.is_alive():p.terminate();p.join()
if __name__=='__main__':main()
