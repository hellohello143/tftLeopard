"""Generated-only instrumentation of the original synthetic marker baseline.
Not a replacement for detect() and must never run on real gameplay."""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import localize
import numpy as np

PIN='06015248c967dac63efbb6fc8110b8a9a98768b1a6ce158174ebb0aa6a97a15a'


def trace_generated_baseline(rgb,*,generated_fixture):
    if generated_fixture is not True:raise ValueError('generated test fixture required')
    if hashlib.sha256(Path(localize.__file__).read_bytes()).hexdigest()!=PIN:raise ValueError('synthetic marker dependency changed')
    f,markers=localize.get_candidates(rgb);h,w=rgb.shape[:2]
    rows=[{'id':f'p{i}','box':localize.baseline_box(m,w,h),'identity_candidate':None} for i,m in enumerate(markers)]
    def keep(r):
        return {'parents':[r['id']],'child':r['id'],'reason':'keep','suppressor':None}
    def drop(r,reason,sup=None):
        return {'parents':[r['id']],'child':None,'reason':reason,'suppressor':sup}
    raw=dict(stage='raw',rows=rows,dispositions=[])
    rank=dict(stage='rank_cap',rows=rows,dispositions=[keep(r) for r in rows])
    # Mirror only the actual generated synthetic baseline's boolean predicate.
    # Baseline has no rank cap, no champion classifier and no regression.
    scores=(f[:,2]>=2.8)&(f[:,3]>=.58)&(f[:,0]>=12)&(f[:,1]>=2)&(f[:,1]<=10)
    eligible=[i for i in range(len(rows)) if scores[i]]
    classified=dict(stage='classification',rows=[rows[i] for i in eligible],
                    dispositions=[keep(r) if scores[i] else drop(r,'drop_classification') for i,r in enumerate(rows)])
    kept=[];disp=[]
    for i in eligible:
        sup=next((j for j in kept if localize.iou(markers[i],markers[j])>.45),None)
        if sup is not None:disp.append(drop(rows[i],'suppress_nms',rows[sup]['id']))
        else:kept.append(i);disp.append(keep(rows[i]))
    final=dict(stage='nms_final',rows=[rows[i] for i in kept],dispositions=disp)
    actual=localize.detect(rgb,None,0,baseline=True)
    reconstructed=[{'marker_xyxy':markers[i],'estimated_body_xyxy':rows[i]['box'],'marker_score':1.,
                    'zone':'unknown','occupancy':'unknown','entity_kind':'unknown','evidence_status':'unreviewed_candidate'} for i in kept]
    if reconstructed!=actual:raise ValueError('instrumentation did not reproduce actual generated baseline output')
    return [raw,rank,classified,final]
