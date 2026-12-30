"""Frozen synthetic-trained rail proposals on manually reviewed local stills."""
from __future__ import annotations
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import argparse,hashlib,json,sys,time
from pathlib import Path
import joblib
import numpy as np
from PIL import Image
from rail import detect
P=Path(__file__).resolve().parent;E=P.parent;S=E/'scale-stable-marker';sys.path.insert(0,str(S))
from evaluate_stable import get_sets
F=E/'fast-region-proposals';sys.path.insert(0,str(F))
from evaluate import pairs,pct,sha,load,detect_hybrid
from proposals import ious
from native_marker import load_backend
def run(out,weight,rep,so):
    protocol=json.loads((P/'private/frozen-keane-inputs.json').read_text())
    assert sha(P/'rail.py')==protocol['predictor_sha256'] and sha(weight)==protocol['model_sha256']
    model=joblib.load(weight);m,cut=load(E/'v2/weights.npz');marker=detect_hybrid if so is None else load_backend(so).detect_hybrid
    k=json.loads((P/'private/keane-manual-frozen.json').read_text())['rows'];assert [r['source_sha256'] for r in k]==protocol['files']
    sets={'keane_'+r['scene']:[(Path(r['file']),r['source_sha256'],[(e['xyxy'],e['rgb_crop_sha256']) for e in r['boxes']])] for r in k}
    kr=json.loads((S/'private/new-korea-blind.json').read_text())['fresh_Korean_partial_positives']
    sets['korean_creator_crops']=[(Path(r['file']),r['source_sha256'],[(e['xyxy'],e['rgb_crop_sha256']) for e in r['boxes']]) for r in kr]
    sets.update(get_sets());agg={};seen=set()
    for group,rows in sets.items():
        arms={n:dict(frames=0,proposals=0,matched=0,refs=0,wall=[]) for n in ('prior','rail','union')}
        for fi,(f,dig,refs) in enumerate(rows):
            if not f.is_absolute(): f=E.parent.parent/f
            assert sha(f)==dig and dig not in seen;seen.add(dig)
            with Image.open(f) as im:
                rgb=im.convert('RGB')
                for b,d in refs:assert hashlib.sha256(rgb.crop(b).tobytes()).hexdigest()==d
            def pred(arm):
                with Image.open(f) as im:
                    rgb=im.convert('RGB');base=[z['estimated_body_xyxy'] for z in marker(np.asarray(rgb),m,cut)] if arm!='rail' else []
                    rr=[x['body_xyxy'] for x in detect(rgb,model)] if arm!='prior' else []
                    if arm!='union':return base or rr
                    for bb in rr:
                        if not base or np.max(ious(bb,base))<.48:base.append(bb)
                    return base
            for arm,st in arms.items():
                bb=pred(arm);st['frames']+=1;st['refs']+=len(refs);st['proposals']+=len(bb);st['matched']+=pairs(bb,[x[0] for x in refs])
            for t in range(rep):
                order=list(arms);order=order[(fi+t)%3:]+order[:(fi+t)%3]
                for arm in order:
                    ts=time.perf_counter_ns();pred(arm);arms[arm]['wall'].append((time.perf_counter_ns()-ts)/1e6)
        for st in arms.values():
            ts=st.pop('wall');n=st['matched'];p=st['proposals'];g=st['refs']
            st.update(missed=g-n,unmatched=p-n,label_relative_precision=n/max(p,1),label_relative_recall=n/max(g,1),label_relative_f1=2*n/max(1,p+g),timed_calls=len(ts),p50_ms=pct(ts,.5),p95_ms=pct(ts,.95))
        agg[group]=arms
    result={'scope':'Research object proposals only, same frozen procedural model and threshold in every cohort. No training on real source pixels or boxes. Primary Keane two distinct scenes in one VOD (carousel item offers separated from scout board). Korean same-VOD pair are zoomed, partial selected positives; incomplete references mean unmatched is NOT established false positive. No IDs, occupancy, or real-world confidence calibration. Original marker unchanged; timed region proposals plus decode and all preprocessing, no identity. Shared CPU repeat timing; single-frame p95 unstable. Re-evaluated development cohorts are not fresh independent matches.',
       'marker_backend':'opt-in local bit-parity native backend' if so is not None else 'original numpy',
       'threshold':model['threshold'],'model_sha256':sha(weight),'frozen_source_sha256':sha(P/'rail.py'),
       'primary_predeclaration_sha256':sha(P/'private/frozen-keane-inputs.json'),'primary_reference_sha256':sha(P/'private/keane-manual-frozen.json'),'cohorts':agg}
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:{n:[v['matched'],v['proposals'],v['refs'],round(v['p95_ms'],1)] for n,v in arms.items()} for k,arms in agg.items()}))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',required=True,type=Path);a.add_argument('--weight',required=True,type=Path)
    a.add_argument('--so',type=Path);a.add_argument('--repeat',type=int,default=3);v=a.parse_args();run(v.out,v.weight,v.repeat,v.so)
