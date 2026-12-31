"""Dim recovery v2: exact short-circuit and conservative source-edge safety.
Original exposure variant retained separately; frozen ordinary source-stage
base unchanged. A dim source-edge stage with incomplete physical source
proof may be withheld, never overwritten. No novel source label tuning.
"""
from __future__ import annotations
import time
from lowres_dim_exposure_candidate import F,base,exposure,brighter,source_shape,source_pp,supporting_coin,original_coin_support,panel_origin_agreed
import lowres_source_predictor as v2

def source_edge_incomplete(im,field,p99):
    b=field.get('roi')
    if field.get('value') is None or b is None or p99>145:return False
    at_edge=(b[0]==0 or b[1]==0 or b[2]==im.width or b[3]==im.height)
    return bool(at_edge and not source_shape(im,b,F[0]))

def predict(im):
    t=time.perf_counter_ns();z=base.predict(im)
    if z['status']!='research_candidate_only':return z
    _,p,_=exposure(im,F);stage=z['fields'][F[0]];veto=source_edge_incomplete(im,stage,p['stage'])
    if veto:
        stage['attempts'].append({'roi':stage['roi'],'source':'dim_original_edge_completeness_veto','attempted':False,'eligible':False,'readback':{'value':None,'pp_inferences':0},'prior_candidate':stage['value']});stage.update(value=None,roi=None,reason='dim_source_edge_stage_geometry_uncertain')
    missing=[f for f,w in z['fields'].items() if w['value'] is None and not(f==F[0] and veto)]
    if not missing:
        if veto:z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6
        return z
    a,p,plan=exposure(im,missing);z['dim_exposure_audit']={'p99':p,'gain_plan':plan,'attempted':False,'normalization_model_calls':0,'source_edge_veto':veto}
    if not plan:return z
    first=base.predict(brighter(a,plan,0));z['dim_exposure_audit'].update(attempted=True,normalization_model_calls=1);pending={}
    for f in missing:
        kind='stage' if f==F[0] else 'economy'
        if kind not in plan:continue
        dest=z['fields'][f];s=first['fields'][f];v=s['value'];b=s['roi'];r={'value':None,'source':'dim_exposure_original_pixel_verification','photometric_values':[v,None],'photometric_rois':[b,None],'attempted':True,'eligible':False,'readback':{'value':None,'pp_inferences':0}}
        if v is None or b is None:dest['attempts'].append(r);continue
        prior={q.get('readback',{}).get('value') for q in dest['attempts'] if q.get('readback',{}).get('value') is not None}
        if prior and prior!={v}:dest['attempts'].append(r);continue
        if f!=F[0]:
            # If even duplicated first view cannot establish own panel + raw
            # origin consistency, adding another view cannot satisfy full guard.
            if not panel_origin_agreed(z,first,first):dest['attempts'].append(r);continue
        if not source_shape(im,b,f):dest['attempts'].append(r);continue
        coin=None
        if f==F[2]:
            coin=supporting_coin(first,v)
            if coin is None or not original_coin_support(im,coin,b):dest['attempts'].append(r);continue
        rr=source_pp(im,b,f)
        if rr is None or rr['value']!=v:
            r['readback']={'value':None,'original_source_views':[rr],'pp_inferences':rr['pp_inferences'] if rr else 0};dest['attempts'].append(r);continue
        pending[f]=(r,v,b,coin,rr)
    if not pending:
        z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return z
    second=base.predict(brighter(a,plan,1));z['dim_exposure_audit']['normalization_model_calls']=2
    for f,(r,v,b,coin,rr) in pending.items():
        dest=z['fields'][f];s=second['fields'][f];c=s['roi'];r['photometric_values'][1]=s['value'];r['photometric_rois'][1]=c;r['readback']={'value':None,'original_source_views':[rr],'pp_inferences':rr['pp_inferences']}
        if s['value']!=v or c is None or v2.overlap(b,c)<.32:dest['attempts'].append(r);continue
        if f!=F[0] and not panel_origin_agreed(z,first,second):dest['attempts'].append(r);continue
        if not source_shape(im,c,f):dest['attempts'].append(r);continue
        if f==F[2]:
            cc=supporting_coin(second,v)
            if cc is None or v2.overlap(coin,cc)<.30 or not original_coin_support(im,cc,c):dest['attempts'].append(r);continue
            r['original_coin_rois']=[coin,cc]
        q=source_pp(im,c,f) if c!=b else rr;r['readback']={'value':v if q and q['value']==v else None,'original_source_views':[rr,q],'pp_inferences':rr['pp_inferences']+(q['pp_inferences'] if q and c!=b else 0)};r['roi']=b;r['eligible']=True;dest['attempts'].append(r)
        if r['readback']['value'] is not None:dest.update(value=v,roi=b,reason='agreed_exposure_views_and_original_source_complete_token')
    z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return z

def configure():base.configure();return predict
