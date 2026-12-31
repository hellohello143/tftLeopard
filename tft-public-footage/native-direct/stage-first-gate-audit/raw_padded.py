"""Opt-in existing stage guard-crop raw view, no new geometry proposals."""
import time
import lowres_stage_track_candidate as old
F=old.F
REASON='existing_rail_complete_pair_raw_source_guard_corroboration'
def eligible_readback(r):
    if not r.get('pp_views') or not r.get('source_guard_roi'):return None
    a=r['pp_views'][0];v=a.get('pair')
    if v is None or not a.get('literal_dash') or a.get('score',0)<.90:return None
    parsed={p['pair'] for p in r['pp_views'] if p.get('pair') is not None}
    fast={p for p in r.get('fast_views',[]) if p is not None}
    if parsed!={v} or (fast and fast!={v}):return None
    return v
def same_rail(im,b,q,tracks):
    if b==q or q!=old.v2.enlarged(b,1,1):return False
    if not (old.complete_support(im,b) and old.complete_support(im,q) and old.dash_evidence(im.crop(b)) and old.dash_evidence(im.crop(q))):return False
    x=old.linked_rail(im,b,tracks);y=old.linked_rail(im,q,tracks)
    return bool(x and y and x['source_track_roi']==y['source_track_roi'] and x['layout']==y['layout'])
def predict(im):
    t=time.perf_counter_ns();z=old.predict(im);audit={'raw_guard_reads':0,'corroborated':0,'admitted':False}
    if z['status']!='research_candidate_only' or z['fields'][F]['value'] is not None:return z,audit
    f=z['fields'][F];a=f['attempts']
    if any(q.get('readback',{}).get('value') is not None for q in a):return z,audit
    tr=None;attempts=[];votes=set();conflicts=set();cache={}
    for x in a:
        r=x['readback'];v=eligible_readback(r)
        if v is None:continue
        b=x['roi'];q=r['source_guard_roi']
        if tr is None:tr=old.tracks(im)
        if not same_rail(im,b,q,tr):continue
        if tuple(q) not in cache:
            cache[tuple(q)]=old.raw_pp(im.crop(q),False);audit['raw_guard_reads']+=1
        y=cache[tuple(q)]
        if y['pair'] is not None and y['pair']!=v:conflicts.add(y['pair'])
        val=v if y['pair']==v and y['literal_dash'] and y['score']>=.90 else None
        if val is not None:votes.add(val);audit['corroborated']+=1
        attempts.append({'roi':b,'source_guard_roi':q,'source':REASON,'eligible':True,'attempted':True,'readback':{'value':val,'original_raw_pp':r['pp_views'][0],'raw_guard_pp':y,'pp_inferences':1}})
    if not attempts:return z,audit
    # Fail closed for any alternative parsed/fast evidence in existing
    # physically eligible read attempts (even low-score complete pair).
    existing=set()
    for x in a:
        r=x['readback'];existing.update(p['pair'] for p in r.get('pp_views',[]) if p.get('pair') is not None)
        existing.update(v for v in r.get('fast_views',[]) if v is not None)
        existing.update(v['value'] for v in r.get('views',[]) if v.get('value') is not None)
    if len(votes)==1 and not conflicts and (not existing or existing==votes):
        v=next(iter(votes));w=next(x for x in attempts if x['readback']['value']==v)
        f.update(value=v,roi=w['roi'],reason=REASON);audit['admitted']=True
    else:
        # Keep attempted evidence diagnostic but do not record a candidate as admitted.
        for x in attempts:x['readback']['value']=None
    f['attempts'].extend(attempts);z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6
    return z,audit
