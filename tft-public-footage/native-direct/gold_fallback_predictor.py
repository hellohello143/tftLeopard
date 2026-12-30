"""Candidate V3.2: frozen V3.1 with bounded complete-token gold recovery.

Only apply on a previously accepted shop panel where the fast pipeline
returned no gold. Rerank by neither OCR value nor target. Keep conflicts as
unknown. At most two distinct broad regions (two PP scales each).
"""
from __future__ import annotations
import time
import native_direct_predictor as d
import direct_fast_predictor as fast

def predict(image, diagnostic_all_fields=False):
    t=time.perf_counter_ns()
    out=fast.predict(image,diagnostic_all_fields)
    if out['status']!='research_candidate_only' or not out['panel_eligible']:
        return out
    f='economy.gold';result=out['fields'][f]
    if result['value'] is not None:return out
    p,_=d.load();panel=out['panel_geometry_evidence']
    region=d.region_shift(panel,f)
    candidates=d.candidate_boxes(image,f,d.hints_shift(p,panel,f),search_region=region)
    boxes=[];seen=[]
    for q in candidates:
        b=d.complete_context(q['roi'],f,region)
        if any(fast.overlap(b,x)>.85 for x in boxes):continue
        if not d.full_token_geometry(image,b):continue
        boxes.append(b)
        read=d.pp_fast(image.crop(b),f,True)
        seen.append(dict(roi=b,geometry_score=q['geometry_score'],attempted=True,eligible=True,
                         readback=read,stage='bounded_broad_gold_backup'))
        if len(boxes)==2:break
    vals={x['readback']['value'] for x in seen if x['readback']['value'] is not None}
    result['attempts'].extend(seen)
    if len(vals)==1:
        best=next(x for x in seen if x['readback']['value'] is not None)
        result.update(value=best['readback']['value'],roi=best['roi'],reason='broad_complete_token_two_scale_gold_backup')
    else:result['reason']='broad_gold_absent_or_conflicting'
    out['elapsed_ms']=(time.perf_counter_ns()-t)/1e6
    return out
