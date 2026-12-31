"""Unpromoted geometry arm retaining prior explicit-JA policy."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'level-explicit-locale-audit'))
import locale_route as base
# Additive geometry only; no reader or parser changes.
from rows import proposals,merged

def predict(im,evidence,reader):
    start=time.perf_counter_ns();audit={'route':'original','v5_lexical_reads':0,'digit_attempts':0,'candidate_rows':0,'extra_rows':0}
    if not base.eligible(im,evidence):return base.original.predict(im),audit
    audit['route']='known_ja';z=base.original.base.predict(im)
    if z['status']!='research_candidate_only' or not z.get('panel_eligible'):return z,audit
    o=z['fields'][base.F];prior=o['value'];pan=z['panel_geometry_source_origin_xy']
    old=base.original.v3.level_rows(im,{'panel_origin_xy':[2*v for v in pan]})+base.original.loc.source_rows(im,pan)
    raw=merged(old,proposals(im,pan));audit['extra_rows']=len(raw)-len(merged(old,[]));valid=set();attempts=[]
    for d,full in raw:
        audit['candidate_rows']+=1;sem,views=base.lexical(im,full,reader);audit['v5_lexical_reads']+=len(views)
        a={'roi':d,'label_roi':full,'source':base.REASON,'readback':{'value':None,'whole_label_views':views,'pp_inferences':len(views)}}
        if sem is not None:
            v,b,ds=base.original.v31.rescue_digit(im,d);audit['digit_attempts']+=1;a['roi']=b;a['readback']['digit_views']=ds;a['readback']['pp_inferences']+=len(ds)
            if v is not None and sem[1]==v:a['readback']['value']=v;valid.add(v)
        attempts.append(a)
    o['attempts'].extend(attempts);v=base.choose(valid,prior)
    if v is None:o.update(value=None,roi=None,reason='known_ja_semantic_label_unavailable_or_conflicting')
    else:
        a=next(a for a in attempts if a['readback']['value']==v);o.update(value=v,roi=a['roi'],reason=base.REASON)
    z['elapsed_ms']=(time.perf_counter_ns()-start)/1e6
    return z,audit
