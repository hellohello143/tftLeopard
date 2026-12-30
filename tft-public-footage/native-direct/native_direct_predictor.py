"""V3 direct source-bound modern geometry candidates. No game-state truth or live use.
All source-specific geometry derived from dev/staged reviews, no source pixels trained.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,hashlib,time,sys,re,collections
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent;W=P.parent.parent
from geometry import panel_candidates,candidate_boxes
sys.path.insert(0,str(P.parent/'native-highres'));from predictor_v2 import stage_location_evidence,stage_read,pp_fast,parse,expand
from predictor_v2 import read_level,robust,prior
PROFILE_SHA='081baec9d355f2177e4965aac4e54123f21614a579e44d0f7f15c7b81f37c270';PANEL_SHA='3809e01ac05f967a538813f2d82b333d466490f7fab7a9391767d1f0ba9c88a4'
FIELDS=('phase.round_raw','lobby.level','economy.gold')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
@lru_cache(maxsize=1)
def load():
    a=P/'private/direct-profile.json';b=P/'private/panel-policy.json';assert sha(a)==PROFILE_SHA and sha(b)==PANEL_SHA;return json.loads(a.read_text()),json.loads(b.read_text())
def panel_gate(z,c):return bool(z['score']>=c['score_threshold'] and z['rail_dark']>=c['rail_dark_threshold'] and z['divider_mean']>=c['divider_mean_threshold'])
def region_shift(panel,f):
    x,y=panel['panel_origin_xy'];z=(x+5,y-22,x+89,y+28) if f=='lobby.level' else (x+409,y-22,x+515,y+28);return [max(0,z[0]),max(0,z[1]),min(1280,z[2]),min(720,z[3])]
def hints_shift(profile,panel,f):
    x,y=panel['panel_origin_xy'];return [[max(0,a+x),max(0,b+y),min(1280,c+x),min(720,d+y)] for a,b,c,d in profile['panel_relative_glyph_geometry'][f]]
def complete_context(b,field,search):
    a,y,c,d=b;cx=(a+c)/2;cy=(y+d)/2;ww=max(c-a,24 if field=='lobby.level' else 54);hh=max(d-y,18);return [max(search[0],round(cx-ww/2)),max(search[1],round(cy-hh/2)),min(search[2],round(cx+ww/2)),min(search[3],round(cy+hh/2))]
def full_token_geometry(image,box):
    # Reject too narrow/flat regions; visible foreground touching both side borders implies possible clipping.
    g=np.array(image.crop(box).convert('L'),np.float32)/255
    if g.shape[0]<6 or g.shape[1]<8:return False
    lo,hi=np.quantile(g,[.1,.95]);
    if hi-lo<.10:return False
    fg=g>=lo+.68*(hi-lo);return not(float(fg[:,:1].mean())>.55 or float(fg[:,-1:].mean())>.55)
def raw_gold(im):
    a=robust(im,'economy.gold',1.);b=prior(im,'economy.gold');v=a['value'] if a['value'] is not None and a['value']==b['value'] else None;return {'value':v,'robust':a['value'],'prior':b['value']}
def field_read(image,f,roi,search):
    b=complete_context(roi,f,search);complete=full_token_geometry(image,b);tight=image.crop(roi);broad=image.crop(b)
    if not complete:return {'value':None,'reason':'full_token_boundaries_uncertain','geometry_roi':b,'complete_token_geometry':False,'pp_inferences':0}
    fast=read_level(tight) if f=='lobby.level' else raw_gold(tight)
    # Complete native PP token over expanded region; one-view confirmation only if independent
    # fast readers agree; any 11 or 4-digit number needs two complete-token PP views.
    pp=pp_fast(broad,f,False);v=fast['value'] if fast['value'] is not None and pp['value']==fast['value'] and ((f=='lobby.level' and fast['value']<=10) or (f=='economy.gold' and fast['value']<1000)) else None
    if v is None and pp['value'] is not None:
        pp=pp_fast(broad,f,True);v=pp['value']
    return {'value':v,'score':pp.get('score'),'reason':'complete_token_candidate' if v is not None else 'full_token_consensus_withheld','geometry_roi':b,'complete_token_geometry':complete,'fast':fast,'pp':pp,'pp_inferences':pp['pp_inferences']}
def select(attempts):
    good=[x for x in attempts if x['eligible'] and x['readback'].get('value') is not None];vals={x['readback']['value'] for x in good};return max(good,key=lambda x:x['geometry_score']) if good and len(vals)==1 else None

def predict(image:Image.Image,diagnostic_all_fields=False):
    start=time.perf_counter_ns();p,policy=load();image=image.convert('RGB')
    if image.size!=(1280,720):return {'status':'unsupported_viewport','fields':{f:{'value':None,'roi':None,'attempts':[]} for f in FIELDS},'elapsed_ms':(time.perf_counter_ns()-start)/1e6,'game_state':None}
    t0=time.perf_counter_ns();pan=panel_candidates(image)[0];shop_ok=panel_gate(pan,policy);t1=time.perf_counter_ns();out={}
    st=[]
    for q in candidate_boxes(image,'phase.round_raw',p['glyph_hypotheses']['phase.round_raw'])[:3]:
        b=q['roi'];crop=image.crop(b);e=stage_location_evidence(crop);a=stage_read(crop) if e['eligible'] or diagnostic_all_fields else {'value':None,'reason':'local_glyph_location_withheld','pp_inferences':0};st.append(q|{'eligible':e['eligible'],'location_evidence':e,'readback':a,'attempted':bool(e['eligible'] or diagnostic_all_fields)})
    win=select(st);out['phase.round_raw']={'value':win['readback']['value'] if win else None,'roi':win['roi'] if win else None,'reason':'complete_stage_token_with_location' if win else 'ambiguous_or_unavailable_stage','attempts':st,'accepted_game_state':None};t2=time.perf_counter_ns()
    for f in ('lobby.level','economy.gold'):
        results=[]
        if shop_ok or diagnostic_all_fields:
            search=region_shift(pan,f);h=hints_shift(p,pan,f);proposals=candidate_boxes(image,f,h,search_region=search)
            # Candidate geometry ranking only; field acceptance independent of other economy field.
            for q in proposals[:(5 if f=='lobby.level' else 3)]:
                a=field_read(image,f,q['roi'],search);results.append(q|{'eligible':shop_ok,'readback':a,'attempted':True})
        w=select(results);out[f]={'value':w['readback']['value'] if w else None,'roi':w['readback'].get('geometry_roi',w['roi']) if w else None,'reason':'shop_panel_and_field_complete_token_candidate' if w else 'own_panel_or_full_field_token_withheld','attempts':results,'accepted_game_state':None}
    t3=time.perf_counter_ns();return {'status':'research_candidate_only','fields':out,'viewport':[0,0,1280,720],'panel_geometry_evidence':pan,'panel_eligible':shop_ok,'game_state':None,'elapsed_ms':(t3-start)/1e6,'phase_ms':{'load_normalize':(t0-start)/1e6,'shop_geometry':(t1-t0)/1e6,'stage_geometry_read':(t2-t1)/1e6,'economy_geometry_read':(t3-t2)/1e6}}
