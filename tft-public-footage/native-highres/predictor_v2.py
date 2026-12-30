"""Frozen high-res source-bound candidate profile v2, no preview pixel fitting.
Independent shop-panel visual evidence + paired economy readback; location and complete-token evidence.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,hashlib,re,time,sys
from pathlib import Path
from functools import lru_cache
import numpy as np,joblib
from PIL import Image
from scipy.ndimage import label,find_objects
from predictor import P,W,FIELDS,PROFILE_SHA,native_box,robust,prior,closed_level,read_stage,read_level,pp_reader,parse_gold
from shop_gate import gate

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
@lru_cache(maxsize=1)
def load():
    f=P/'private/highres-profile.json';assert sha(f)==PROFILE_SHA;m=P/'private/shop-gate-freeze.json';cfg=json.loads(m.read_text());p=P/'private/shop-gate.joblib';assert sha(p)==cfg['model_sha256'];return json.loads(f.read_text()),joblib.load(p)

def expand(b,minwidth,minheight=0):
    a,c,x,y=b;w=x-a;h=y-c;cx=(a+x)/2;cy=(c+y)/2;ww=max(w,minwidth);hh=max(h,minheight);return [max(0,round(cx-ww/2)),max(0,round(cy-hh/2)),min(1280,round(cx+ww/2)),min(720,round(cy+hh/2))]
def parse(f,s):
    s=s.strip()
    if f=='economy.gold':return parse_gold(s)
    if f=='lobby.level':
        m=re.fullmatch(r'(?:(?:lvl?\.?)\s*)?(11|10|[1-9])',s,re.I);return int(m.group(1)) if m else None
    s=s.replace('–','-').replace('‐','-').replace(' ','');return s if re.fullmatch(r'[1-9]-[1-9]',s) else None

def pp_fast(crop,f,need_two=True):
    # Fixed two native-aspect complete-token views. Early skip if raw grammar/score invalid;
    # two-view agreement requires both, so the second cannot rescue an invalid first view.
    reader=pp_reader();s,p=reader.read(crop);v=parse(f,s);attempts=[{'value':v,'score':p,'literal_comma':',' in s,'full_token_valid':v is not None}]
    if v is None or p<.90:return {'value':None,'raw_value':v,'score':p,'attempts':attempts,'reason':'raw_full_token_not_reliable','pp_inferences':1}
    if not need_two:return {'value':v,'raw_value':v,'score':p,'attempts':attempts,'reason':'one_view_diagnostic_only','pp_inferences':1}
    s2,p2=reader.read(crop.resize((crop.width*2,crop.height*2),Image.Resampling.LANCZOS));v2=parse(f,s2);attempts.append({'value':v2,'score':p2,'literal_comma':',' in s2,'full_token_valid':v2 is not None});z=v if v==v2 and p2>=.90 else None
    return {'value':z,'raw_value':v,'score':min(p,p2),'attempts':attempts,'reason':'complete_token_two_view_agreement' if z is not None else 'view_disagreement','pp_inferences':2}

def stage_location_evidence(crop):
    # Generic independent local ink/shape check, no thresholds fitted from modern thumbnails.
    # Stage ROI must contain non-flat high-contrast glyph-like connected groups; source profile bounds fixed.
    g=np.array(crop.convert('L'),np.float32)/255;h,w=g.shape;lo=float(np.quantile(g,.10));hi=float(np.quantile(g,.95));contrast=hi-lo
    if min(w,h)<6 or contrast<.12:return {'eligible':False,'contrast':contrast,'components':0,'ink_fraction':0.}
    mask=g>=lo+.62*contrast;z,n=label(mask);cnt=0
    for a in find_objects(z):
        if a is None:continue
        yy,xx=a;ww=xx.stop-xx.start;hh=yy.stop-yy.start
        if ww>=1 and hh>=max(2,round(.16*h)) and ww<=w*.75 and hh<=h:cnt+=1
    frac=float(mask.mean());return {'eligible':bool(cnt>=2 and .025<=frac<=.78),'contrast':contrast,'components':cnt,'ink_fraction':frac}

def stage_read(im):
    # Fast two prior native readers; fallback PP complete-token only if disagreement/abstention.
    a=read_stage(im);pp=None
    if a['value'] is None:
        pp=pp_fast(im,'phase.round_raw',True)
        if pp['value'] is not None:a={'value':pp['value'],'score':pp['score'],'method':'pp_complete_token_two_view'}
    return a|{'pp':pp,'pp_inferences':pp['pp_inferences'] if pp else 0}

def level_read(image,region):
    t=native_box(region['tight']);bro=expand(t,24,max(12,t[3]-t[1]));a=read_level(image.crop(t));pp=None
    # If one/two digit crop could be clipped, verify expanded token with PP. Closed level 1..10
    # remains useful but cannot authorize a truncated level 11. One PP corroboration + matching
    # independent closed+robust result is sufficient only for exact complete token <=10.
    pp=pp_fast(image.crop(bro),'lobby.level',False);v=a['value'] if a['value'] is not None and pp['value']==a['value'] else None
    if v is None and pp['value'] is not None:
        pp=pp_fast(image.crop(bro),'lobby.level',True);v=pp['value']
    return {'value':v,'score':pp['score'],'native_roi':t,'expanded_roi':bro,'fast_readback':a,'pp':pp,'method':'complete_level_candidate' if v is not None else 'withheld_level_token','pp_inferences':pp['pp_inferences']}

def gold_read(image,region):
    t=native_box(region['tight']);# include complete 4-digit token, not clipped 1/2 digit box
    b=expand(t,44,max(16,t[3]-t[1]+2));a=robust(image.crop(t),'economy.gold',1.);z=prior(image.crop(t),'economy.gold');fast=a['value'] if a['value'] is not None and a['value']==z['value'] else None
    pp=pp_fast(image.crop(b),'economy.gold',False);v=fast if fast is not None and pp['value']==fast and fast<1000 else None
    if v is None and pp['value'] is not None:
        # 4-digit/comma or mismatch requires full token proof from two native views. No fallback to substring.
        pp=pp_fast(image.crop(b),'economy.gold',True);v=pp['value']
    return {'value':v,'score':pp['score'],'native_roi':t,'expanded_roi':b,'fast_robust':a['value'],'fast_prior':z['value'],'pp':pp,'method':'complete_gold_candidate' if v is not None else 'withheld_full_gold_token','pp_inferences':pp['pp_inferences']}

def predict(image:Image.Image,diagnostic_all_fields=False):
    start=time.perf_counter_ns();p,shop=load();image=image.convert('RGB')
    if image.size!=(1280,720):return {'status':'unsupported_viewport','fields':{f:{'value':None,'roi':None,'attempts':[]} for f in FIELDS},'game_state':None,'elapsed_ms':(time.perf_counter_ns()-start)/1e6}
    t0=time.perf_counter_ns();shop_evidence=gate(shop,image);t1=time.perf_counter_ns();out={};st=[]
    for r in p['stage_hypotheses']:
        b=native_box(r['tight']);crop=image.crop(b);e=stage_location_evidence(crop);run=e['eligible'] or diagnostic_all_fields;a=stage_read(crop) if run else {'value':None,'reason':'local_location_evidence_withheld','pp_inferences':0};st.append({'roi':b,'eligible':e['eligible'],'location_evidence':e,'readback':a,'attempted':run})
    good=[x for x in st if x['eligible'] and x['readback']['value'] is not None];vals={x['readback']['value'] for x in good};win=max(good,key=lambda x:x['readback'].get('score') or 0) if good and len(vals)==1 else None;out['phase.round_raw']={'value':win['readback']['value'] if win else None,'roi':win['roi'] if win else None,'reason':'source_location_complete_token_candidate' if win else 'ambiguous_or_unsupported_stage_readback','attempts':st,'accepted_game_state':None};t2=time.perf_counter_ns()
    pairs=[]
    for h in p['level_gold_paired_hypotheses']:
        run=shop_evidence['eligible'] or diagnostic_all_fields;l=level_read(image,h['lobby.level']) if run else {'value':None,'reason':'shop_panel_geometry_withheld','pp_inferences':0};g=gold_read(image,h['economy.gold']) if run else {'value':None,'reason':'shop_panel_geometry_withheld','pp_inferences':0};pairs.append({'lobby.level':{'roi':native_box(h['lobby.level']['tight']),'readback':l,'attempted':run},'economy.gold':{'roi':native_box(h['economy.gold']['tight']),'readback':g,'attempted':run},'eligible':shop_evidence['eligible'] and l['value'] is not None and g['value'] is not None})
    gp=[x for x in pairs if x['eligible']];vals={(x['lobby.level']['readback']['value'],x['economy.gold']['readback']['value']) for x in gp};w=gp[0] if gp and len(vals)==1 else None
    for f in ('lobby.level','economy.gold'):out[f]={'value':w[f]['readback']['value'] if w else None,'roi':w[f]['readback'].get('expanded_roi') if w else None,'reason':'shop_geometry_and_paired_complete_tokens' if w else 'shop_or_pair_withheld','attempts':[x[f]|{'eligible':x['eligible']} for x in pairs],'accepted_game_state':None}
    t3=time.perf_counter_ns();return {'status':'research_candidate_only','fields':out,'viewport':[0,0,1280,720],'shop_evidence':shop_evidence,'scene':'own_shop_candidate' if shop_evidence['eligible'] and w else 'unknown_or_no_own_shop','game_state':None,'elapsed_ms':(t3-start)/1e6,'phase_ms':{'load_normalize':(t0-start)/1e6,'shop_gate':(t1-t0)/1e6,'stage_readback':(t2-t1)/1e6,'bottom_readback':(t3-t2)/1e6}}
