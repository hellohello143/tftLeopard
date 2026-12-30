"""V3.1 geometry-only direct modern runtime + tight complete-token grouping.
No test labels/preview pixel fitting; source-bound 1280x720 only, candidate assertions only.
"""
from native_direct_predictor import *
from token_groups import complete_group

def group_read(image,f,group):
    if not group['complete'] or group['roi'] is None:return {'value':None,'reason':'group_completion_withheld','pp_inferences':0}
    b=group['roi'];crop=image.crop(b);fast=read_level(crop) if f=='lobby.level' else raw_gold(crop);pp=None;v=fast['value'];aspect=crop.width/max(1,crop.height);n=group['component_count']
    # Fast readers can be accepted only when complete group is independently bounded and
    # predicted digit count matches plausible short glyph group; 4-digit/11/uncertain width
    # must use exact full PP token. No truncation accepted from old short model.
    short=(f=='lobby.level' and v is not None and v<=9 and n==1 and aspect<1.4) or (f=='economy.gold' and v is not None and v<100 and n==len(str(v)) and aspect<1.8)
    # To reduce correlated reader error while preserving complete-token proof, one PP full
    # view corroborates short fast candidates; otherwise require two-view exact token.
    pp=pp_fast(crop,f,False)
    if short and pp['value']==v:return {'value':v,'reason':'bounded_short_token_plus_independent_pp','score':pp['score'],'fast':fast,'pp':pp,'pp_inferences':pp['pp_inferences'],'geometry_roi':b}
    if pp['value'] is None:return {'value':None,'reason':'complete_token_pp_withheld','fast':fast,'pp':pp,'pp_inferences':pp['pp_inferences'],'geometry_roi':b}
    pp=pp_fast(crop,f,True);return {'value':pp['value'],'reason':'complete_tight_group_two_view_token','score':pp['score'],'fast':fast,'pp':pp,'pp_inferences':pp['pp_inferences'],'geometry_roi':b}
def overlap(a,b):
    i=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return i/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i)
def predict(image:Image.Image,diagnostic_all_fields=False):
    start=time.perf_counter_ns();p,policy=load();image=image.convert('RGB')
    if image.size!=(1280,720):return {'status':'unsupported_viewport','fields':{f:{'value':None,'roi':None,'attempts':[]} for f in FIELDS},'elapsed_ms':(time.perf_counter_ns()-start)/1e6,'game_state':None}
    t0=time.perf_counter_ns();pan=panel_candidates(image)[0];shop_ok=panel_gate(pan,policy);t1=time.perf_counter_ns();out={};st=[]
    # Fast stage reading first for all three location-supported candidates; only PP fallback
    # when there is no unique fast-agreement outcome. Different fast values are conflicting.
    from predictor import read_stage as fast_stage
    for q in candidate_boxes(image,'phase.round_raw',p['glyph_hypotheses']['phase.round_raw'])[:3]:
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
            search=region_shift(pan,f);h=hints_shift(p,pan,f);props=candidate_boxes(image,f,h,search_region=search)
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
