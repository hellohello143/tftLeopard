"""Fixed R3.1 vs R3.4 on prior development/staged data only."""
from __future__ import annotations
import collections,hashlib,json,os,time
from pathlib import Path
import numpy as np
from PIL import Image
import direct_fast_predictor as old
import coin_guarded_predictor as new
P=Path(__file__).resolve().parent;W=P.parents[1];D=W/'tft-vnext-train/modern-hud-qa/private';S=W/'tft-vnext-train/modern-global-acquisition/private'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cohort):
    split,truth,partition={'dev':('highres-live-split-freeze.json','highres-live-consensus-reference.json','development'),'staged':('official-staged-split-freeze.json','official-consensus-reference.json',None)}[cohort]
    rows=json.loads((D/split).read_text())['rows']
    if partition:rows=[r for r in rows if r['partition']==partition]
    assert len(rows)=={'dev':9,'staged':16}[cohort]
    ims={}
    for r in rows:
        n=r['local_name'];path=S/n
        if not path.is_file():
            found=next(q for q in (W/'tft-vnext-train').glob('**/'+n) if q.is_file() and sha(q)==r['source_sha256']);path=found
        assert sha(path)==r['source_sha256']
        ims[r['source_sha256']]=Image.open(path).convert('RGB')
    def sig(z):return {f:v['value'] for f,v in z['fields'].items()}
    models={'fast_v31':old.predict,'coin_v34':new.predict}
    scores={}
    for name,fn in models.items():scores[name]={h:sig(fn(im)) for h,im in ims.items()}
    timings={k:[] for k in models};attempts={k:collections.Counter() for k in models};calls={k:0 for k in models}
    for rep in range(5):
        for i,(h,im) in enumerate(ims.items()):
            keys=list(models) if (i+rep)%2==0 else list(reversed(models))
            for k in keys:
                t=time.perf_counter_ns();z=models[k](im);timings[k].append((time.perf_counter_ns()-t)/1e6)
                assert sig(z)==scores[k][h]
                calls[k]+=1
                for f,field in z['fields'].items():
                    a=[v for v in field.get('attempts',[]) if v.get('attempted')]
                    attempts[k][f]+=len(a)
                    attempts[k][f+':pp_calls_reported']+=sum(v.get('readback',{}).get('pp_inferences',0) for v in a)
    gt=[r for r in json.loads((D/truth).read_text())['rows'] if r['source_sha256'] in ims]
    result={}
    for k,preds in scores.items():
        c=collections.Counter();by=collections.defaultdict(collections.Counter)
        for r in gt:
            v=preds[r['source_sha256']][r['field']];g=r['reference_value'];s=r['status']
            label=('correct' if v==g else 'abstain' if v is None else 'wrong') if s=='agreed_readable' else ('hidden_withheld' if v is None else 'hidden_false') if s=='agreed_hidden' else 'excluded'
            c[label]+=1;by[r['field']][label]+=1
        t=timings[k];result[k]=dict(counts=dict(c),full_frame_calls=calls[k],actual_region_attempts_and_reported_pp_count=dict(attempts[k]),by_field={f:dict(v) for f,v in by.items()},timing_ms={'n':len(t),'p50':round(float(np.median(t)),3),'p95_nearest_rank':round(float(sorted(t)[int(np.ceil(.95*len(t)))-1]),3)})
    return result
if __name__=='__main__':
    print(json.dumps(dict(scope='Known development 9 and staged 16 source only. No new six, prior twelve replay images, or reserved Penguin later screenshots used. Static decoded 1280x720. No training, independent generalization or benchmark-gate claim.',model_sha256=sha(P/'coin_guarded_predictor.py'),cohorts={k:run(k) for k in ['dev','staged']}),indent=2))
