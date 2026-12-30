"""Exact-compute 640 candidate; V2/V3.1 thresholds and readbacks unchanged.
Dedicated standalone predictor; no monkeypatch of live existing policies.
"""
from __future__ import annotations
import time
from PIL import Image
import native_direct_predictor as shared
import lowres_source_predictor as v2
import lowres_source_v3 as v3
import lowres_source_v31 as v31
from lowres_exact_geometry import panel_candidates_roi_fast,candidate_boxes_fast
from coin_anchor_predictor import coin_token_pairs
from token_groups import complete_group
from direct_fast_predictor import overlap
FIELDS=v2.FIELDS

def stage_proposals(im,norm,p):
    f=FIELDS[0];hints=p['glyph_hypotheses'][f];props=candidate_boxes_fast(norm,f,hints)[:4];boxes=[v2.original_box(x['roi']) for x in props]+[v2.original_box(x) for x in hints];out=[]
    for q in boxes:
        if q in out or any(overlap(q,z)>.86 for z in out):continue
        if v2.source_stage_geometry(im,q):out.append(q)
    return out[:8]

def level_proposals(im,norm,pan,p):
    f=FIELDS[1];search=shared.region_shift(pan,f);hints=shared.hints_shift(p,pan,f);props=candidate_boxes_fast(norm,f,hints,search_region=search)[:5];out=[]
    for q in props:
        g=complete_group(norm,q['roi'],search,f)
        if g['roi'] is None or not g['complete']:continue
        b=v2.original_box(g['roi'])
        if any(overlap(b,z)>.72 for z in out):continue
        out.append(b)
    return out[:3]

def coin_fallback(im,norm,policy):
    pan=panel_candidates_roi_fast(norm)[0]
    if not shared.panel_gate(pan,policy):return []
    ppairs=coin_token_pairs(norm,pan)
    if len(ppairs)!=1:return []
    q=ppairs[0]
    if not v3.source_coin_support(im,q):return []
    a=shared.pp_fast(norm.crop(q['roi']),FIELDS[2],False);b=shared.pp_fast(norm.crop(q['guard_roi']),FIELDS[2],False)
    value=a['value'] if a['value'] is not None and a['value']==b['value'] else None
    return [{'roi':v2.original_box(q['roi']),'guard_roi':v2.original_box(q['guard_roi']),'coin_roi':v2.original_box(q['coin_roi']),'readback':{'value':value,'pp_inferences':2,'normalized_views':[a['value'],b['value']]},'source':'source_verified_normalized_complete_coin_fallback'}]

def predict(im):
    t=time.perf_counter_ns();out={f:v2.empty_field() for f in FIELDS}
    if im.size!=(640,360):return {'status':'unsupported_viewport','fields':out,'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t)/1e6}
    im=im.convert('RGB');p,policy=shared.load();pan=panel_candidates_roi_fast(im)[0];ok=shared.panel_gate(pan,policy);norm=im.resize((1280,720),Image.Resampling.BILINEAR);attempts={f:[] for f in FIELDS}
    for b in stage_proposals(im,norm,p):attempts[FIELDS[0]].append({'roi':b,'readback':v2.local_views(im,b,FIELDS[0])})
    if ok:
        for b in level_proposals(im,norm,pan,p):attempts[FIELDS[1]].append({'roi':b,'readback':v2.local_views(im,b,FIELDS[1])})
        coins=v2.coin_proposals(im,pan)
        if len(coins)==1:
            q=coins[0];attempts[FIELDS[2]].append(q|{'readback':v2.local_views(im,q['roi'],FIELDS[2],q['guard_roi'])})
    for f,aa in attempts.items():
        out[f]['attempts']=aa;win=v2.resolve(aa)
        if win is not None:out[f].update(value=win['readback']['value'],roi=win['roi'],reason='source_support_and_complete_spatial_readbacks')
    if ok:
        for f,fn in [(FIELDS[1],lambda:v31.level_fallback(im,pan)),(FIELDS[2],lambda:coin_fallback(im,norm,policy))]:
            z=out[f]
            if z['value'] is not None:continue
            aa=fn();z['attempts'].extend(aa);w=v2.resolve(z['attempts'])
            if w is not None:z.update(value=w['readback']['value'],roi=w['roi'],reason=w['source'])
    return {'status':'research_candidate_only','source_profile':'exact_640x360_source_raster_v32_exact','viewport':[0,0,640,360],'fields':out,'panel_eligible':ok,'panel_geometry_source_origin_xy':[v//2 for v in pan['panel_origin_xy']],'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t)/1e6}

def configure():v2.configure();return predict
