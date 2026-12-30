"""Five fixed dev source hashes only; never selects by model score or reads held-out inputs.

Use with authorized private development manifests saved by the first reviewer.
Only the five development IDs are admitted. No source rows in public reports.
"""
import hashlib,json,statistics,time
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
import predict as base
from predict_r2 import predict as r2
D=base.W/'tft-vnext-train/modern-global-acquisition'
P=base.P
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    manifest=D/'PRIVATE-penguin-dev-source-only.json'
    refs=json.loads(manifest.read_text())
    assert len(refs)==5 and all(r['role']=='development' for r in refs)
    src={}
    for r in refs:
        path=D/r['local_path'];key=r['source_sha256'];assert sha(path)==key
        src[key]=Image.open(path).convert('RGB')
    assert len(src)==5
    prev={x['source_sha256']:x for x in json.loads((P/'private/dev-label-free.json').read_text())}
    assert set(prev)==set(src)
    # Freeze candidate results before scoring from frozen reviewer rows.
    candidates={key:r2(im) for key,im in src.items()}
    labels=json.loads((D/'PRIVATE-penguin-ocr-independent-freeze.json').read_text())['rows']
    dev=[r for r in labels if r['source_sha256'] in src]
    assert len(dev)==15 and all(r['role']=='development' for r in dev)
    def score(pred):
        agg={f:Counter() for f in base.FIELDS}
        for r in dev:
            f=r['field'];v=pred[r['source_sha256']]['fields'][f]['value']
            bucket=agg[f]
            if r['visibility']=='readable':
                bucket['readable']+=1
                bucket['correct' if v is not None and str(v)==str(r['reference_value']) else 'withheld' if v is None else 'wrong']+=1
            else:
                bucket['hidden']+=1;bucket['hidden_false' if v is not None else 'hidden_withheld']+=1
        return {f:dict(c) for f,c in agg.items()}
    # Warm baseline and candidate, pair by source and alternate execution order.
    # No result/frame cache; timings include full frame pixel input + conversion,
    # panel extraction, OCR, policy and structured output. Excludes disk decoding.
    methods={'frozen_r1':base.predict,'candidate_r2':r2};times={k:[] for k in methods}
    for im in src.values():
        for fn in methods.values():fn(im)
    for cycle in range(8):
        for i,(key,im) in enumerate(src.items()):
            order=list(methods) if (cycle+i)%2==0 else list(reversed(methods))
            for name in order:
                st=time.perf_counter_ns();out=methods[name](im)
                times[name].append((time.perf_counter_ns()-st)/1e6)
                fixed=prev[key] if name=='frozen_r1' else candidates[key]
                assert all(out['fields'][f]['value']==fixed['fields'][f]['value'] for f in base.FIELDS)
    report=dict(scope='Five previously seen 1000x525 rendered development derivatives from one creator-group. Same-source development only; 12 holdout screenshots unrun. No hidden targets in this suite; no independent generalization, gate or native performance claim.',
       domain='creator source reports Set19 patch 19.1c; raster derivatives, not verified native captured frames',
       source_count=5,readable_fields=15,prediction_code_sha256=sha(P/'predict_r2.py'),dev_source_manifest_sha256=sha(manifest),
       policy='R2 reviewed on this development set. A level confirmation window expands on right (next digit direction) but not toward HUD icon. Two complete-token spatial readings required. Shop panel evidence gates numeric fields independently of digits. Preserves abstention. No timing-based gate changes.',
       metrics={'frozen_r1':score(prev),'candidate_r2':score(candidates)},timing_ms={m:{'samples':len(a),'p50':round(float(np.percentile(a,50)),3),'p95':round(float(np.percentile(a,95)),3),'max':round(max(a),3)} for m,a in times.items()},timing_scope='40 warm full-frame calls per model; two branches alternated by frame and cycle, decoded in-memory, 5 development images; not 40 independent images or a live-throughput measurement')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
