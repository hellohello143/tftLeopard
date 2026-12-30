"""Native 1280×720 exact geometry-compute experiment, same V3.7 policy.
Existing frozen native and compact modules unmodified. No global geometry
monkeypatch; explicit separate dedicated compact OCR worker only.
"""
from __future__ import annotations
import time
from direct_fast_predictor import *
from coin_anchor_predictor import coin_token_pairs
import native_direct_predictor as shared
from lowres_exact_geometry import panel_candidates_roi_fast,candidate_boxes_fast
from compact_pp_worker import configure_dedicated_worker

def predict_fast_base_exact(image:Image.Image,diagnostic_all_fields=False):
    start=time.perf_counter_ns();p,policy=load();image=image.convert('RGB')
    if image.size!=(1280,720):return {'status':'unsupported_viewport','fields':{f:{'value':None,'roi':None,'attempts':[]} for f in FIELDS},'elapsed_ms':(time.perf_counter_ns()-start)/1e6,'game_state':None}
    t0=time.perf_counter_ns();pan=panel_candidates_roi_fast(image)[0];shop_ok=panel_gate(pan,policy);t1=time.perf_counter_ns();out={};st=[]
    # Fast stage reading first for all three location-supported candidates; only PP fallback
    # when there is no unique fast-agreement outcome. Different fast values are conflicting.
    from predictor import read_stage as fast_stage
    for q in candidate_boxes_fast(image,'phase.round_raw',p['glyph_hypotheses']['phase.round_raw'])[:3]:
        b=q['roi'];crop=image.crop(b);e=stage_location_evidence(crop);run=e['eligible'] or diagnostic_all_fields;a=fast_stage(crop) if run else {'value':None,'reason':'location_withheld'};st.append(q|{'eligible':e['eligible'],'location_evidence':e,'readback':a|{'pp_inferences':0},'attempted':run})
    initial={x['readback']['value'] for x in st if x['eligible'] and x['readback'].get('value') is not None}
    if not initial:
        for x in st:
            if not x['eligible'] and not diagnostic_all_fields:continue
            a=pp_fast(image.crop(x['roi']),'phase.round_raw',True);x['readback']={'value':a['value'],'score':a['score'],'method':'complete_stage_token_pp','pp':a,'pp_inferences':a['pp_inferences']};
    w=select(st);out['phase.round_raw']={'value':w['readback']['value'] if w else None,'roi':w['roi'] if w else None,'reason':'complete_stage_location_candidate' if w else 'stage_conflict_or_withheld','attempts':st,'accepted_game_state':None};t2=time.perf_counter_ns()
    for f in ('lobby.level','economy.gold'):
        results=[];groups=[]
        if shop_ok or diagnostic_all_fields:
            search=region_shift(pan,f);h=hints_shift(p,pan,f);props=candidate_boxes_fast(image,f,h,search_region=search)
            for q in props[:(5 if f=='lobby.level' else 3)]:
                group=complete_group(image,q['roi'],search,f)
                if group['roi'] is None or not group['complete']:continue
                if any(overlap(group['roi'],x['group']['roi'])>.72 for x in groups):continue
                groups.append(q|{'group':group});
                if len(groups)>=3:break
            # Deduplicate complete token hypotheses; each readback on tight complete group, not broad UI panel.
            for q in groups:
                a=group_read(image,f,q['group']);results.append(q|{'eligible':shop_ok,'readback':a,'attempted':True})
        w=select(results);out[f]={'value':w['readback']['value'] if w else None,'roi':w['readback'].get('geometry_roi',w['roi']) if w else None,'reason':'shop_geometry_and_independent_complete_token' if w else 'shop_or_complete_token_withheld','attempts':results,'accepted_game_state':None}
    t3=time.perf_counter_ns();return {'status':'research_candidate_only','fields':out,'panel_geometry_evidence':pan,'panel_eligible':shop_ok,'viewport':[0,0,1280,720],'game_state':None,'elapsed_ms':(t3-start)/1e6,'phase_ms':{'load':(t0-start)/1e6,'panel':(t1-t0)/1e6,'stage':(t2-t1)/1e6,'economy':(t3-t2)/1e6}}

def predict_coin_guarded_exact(image, diagnostic_all_fields=False):
    st=time.perf_counter_ns();out=predict_fast_base_exact(image,diagnostic_all_fields)
    if out['status']!='research_candidate_only' or not out['panel_eligible']:return out
    f='economy.gold';z=out['fields'][f];old=z['value']
    z.update(value=None,roi=None,reason='coin_anchor_required_for_every_gold_value')
    pairs=coin_token_pairs(image,out['panel_geometry_evidence'])
    if len(pairs)==1:
        q=pairs[0];a=shared.pp_fast(image.crop(q['roi']),f,False);g=shared.pp_fast(image.crop(q['guard_roi']),f,False)
        val=a['value'] if a['value'] is not None and a['value']==g['value'] else None
        if old is not None and old!=val:val=None
        z['attempts'].append(dict(**q,eligible=True,attempted=True,geometry_score=0.,readback={'value':val,'pp_inferences':2},method='mandatory_coin_spatial_consensus'))
        if val is not None:z.update(value=val,roi=q['roi'],reason='coin_confirmed_complete_spatial_consensus')
    out['elapsed_ms']=(time.perf_counter_ns()-st)/1e6
    return out

FIELD='phase.round_raw'

def evidence_policy(v, values):
    """One independent exact positive, no contradictory available positives."""
    values=[x for x in values if x is not None]
    return v is not None and bool(values) and all(x==v for x in values)

def predict(image,diagnostic_all_fields=False):
    t=time.perf_counter_ns();out=predict_coin_guarded_exact(image,diagnostic_all_fields)
    if out.get('status')!='research_candidate_only':return out
    stage=out['fields'][FIELD];v=stage.get('value')
    if v is None:return out
    fast=[a for a in stage['attempts'] if a.get('eligible') and a['readback'].get('value')==v and a['readback'].get('method')=='two_sequence_agreement']
    if not fast:return out
    chosen=next((a for a in fast if a.get('roi')==stage['roi']),None)
    if chosen is None:raise RuntimeError('stage winner provenance missing')
    l,y,r,b=chosen['roi'];tight=[l,y,r,b]
    # Include neighboring support on both sides on fallback to avoid
    # agreeing only because the complete first or last digit is clipped.
    expansion=[max(0,l-2),max(0,y-1),min(image.width,r+3),min(image.height,b+2)]
    first=shared.pp_fast(image.crop(tight),FIELD,False)
    observed=[first['value']];calls=first['pp_inferences']
    if first['value'] is None:
        alt=shared.pp_fast(image.crop(expansion),FIELD,False);observed.append(alt['value']);calls+=alt['pp_inferences']
    ok=evidence_policy(v,observed)
    stage['attempts'].append({'roi':tight,'guard_roi':expansion,'eligible':True,'attempted':True,'geometry_score':chosen['geometry_score'],
        'source':'independent_complete_stage_ocr','readback':{'value':v if ok else None,'independent_views':observed,'pp_inferences':calls,'method':'strict_independent_full_token_match'}})
    if not ok:stage.update(value=None,roi=None,reason='fast_sequence_missing_independent_exact_support')
    else:stage['reason']='fast_sequence_independent_complete_stage_match'
    out['elapsed_ms']=(time.perf_counter_ns()-t)/1e6
    return out


def configure():
    configure_dedicated_worker();return predict
