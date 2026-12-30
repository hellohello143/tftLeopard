"""Exact rendered creator-derivative profile only; no native viewport or independent patch claim.
No manual truth/source ID input. Shop geometry independent of economy OCR.
"""
from pathlib import Path
import sys,json,hashlib,time
from functools import lru_cache
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent;W=P.parent.parent
sys.path.insert(0,str(P.parent/'native-direct'));from geometry import panel_candidates
sys.path.insert(0,str(P.parent/'native-highres'));from predictor_v2 import stage_read,pp_fast,stage_location_evidence,read_level,robust,prior
FIELDS=('phase.round_raw','lobby.level','economy.gold')
@lru_cache(maxsize=1)
def load():
    return json.loads((P/'private/profile.json').read_text()),json.loads((P.parent/'native-direct/private/panel-policy.json').read_text())
def shop_visible(z,c):return bool(z['score']>=c['score_threshold'] and z['rail_dark']>=c['rail_dark_threshold'] and z['divider_mean']>=c['divider_mean_threshold'])
def boundary_clear(im,box):
    a,b,c,d=box;g=np.array(im.crop((max(0,a-3),max(0,b),min(im.width,c+5),min(im.height,d))).convert('L'),np.float32)/255
    if g.size==0:return False
    lo,hi=np.quantile(g,[.1,.95]);
    if hi-lo<.10:return False
    mask=g>=lo+.65*(hi-lo);# margin must not have substantial aligned foreground, a possible neighboring digit
    left=mask[:,:min(2,mask.shape[1])].mean();right=mask[:,-min(3,mask.shape[1]):].mean();return bool(left<.25 and right<.25)
def complete_numeric(im,box,f):
    # Tight source profile and spatial guard; PP exact grammar only, no substring.
    a,b,c,d=box;t=im.crop(box);z=pp_fast(t,f,True);guard=[max(0,a-2),max(0,b-1),min(im.width,c+(18 if f=='economy.gold' else 9)),min(im.height,d+1)];w=pp_fast(im.crop(guard),f,True);clear=boundary_clear(im,box);v=None;reason='uncertain_full_token'
    if w['value'] is not None and z['value'] is not None and w['value']==z['value']:v=w['value'];reason='tight_and_guard_complete_tokens_agree'
    elif w['value'] is not None and w['value']>=1000 and f=='economy.gold':v=w['value'];reason='full_four_digit_guard_two_view_evidence'
    elif z['value'] is not None and clear and w['value'] is None:v=z['value'];reason='tight_complete_token_and_clear_neighbor_boundaries'
    return {'value':v,'reason':reason,'tight':z,'guard':w,'guard_roi':guard,'boundary_clear':clear,'pp_inferences':z['pp_inferences']+w['pp_inferences']}
def predict(im:Image.Image,diagnostic_all_fields=False):
    start=time.perf_counter_ns();p,c=load();im=im.convert('RGB');
    if list(im.size)!=p['dimensions']:return {'status':'unsupported_derivative_geometry','fields':{f:{'value':None,'roi':None,'attempted':False} for f in FIELDS},'game_state':None}
    panel=panel_candidates(im)[0];eligible=shop_visible(panel,c);out={}
    b=p['fixed_boxes']['phase.round_raw'];e=stage_location_evidence(im.crop(b));a=stage_read(im.crop(b)) if e['eligible'] or diagnostic_all_fields else {'value':None,'reason':'stage_location_withheld'};out['phase.round_raw']={'value':a['value'] if e['eligible'] else None,'roi':b,'eligible':e['eligible'],'readback':a,'attempted':e['eligible'] or diagnostic_all_fields,'location_evidence':e}
    for f in ('lobby.level','economy.gold'):
        b=p['fixed_boxes'][f];r=complete_numeric(im,b,f) if eligible or diagnostic_all_fields else {'value':None,'reason':'panel_geometry_withheld'};out[f]={'value':r['value'] if eligible else None,'roi':b,'eligible':eligible,'readback':r,'attempted':eligible or diagnostic_all_fields}
    return {'status':'source_bound_derivative_candidate_only','fields':out,'panel_eligible':eligible,'panel_geometry_evidence':panel,'game_state':None,'elapsed_ms':(time.perf_counter_ns()-start)/1e6}
