"""Frozen source-bound 1280x720 board-profile research. Candidate values, no accepted game state."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import hashlib,json,re,sys,time,collections
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageOps
import numpy as np,joblib
P=Path(__file__).resolve().parent;W=P.parent.parent
sys.path.insert(0,str(P.parent/'native-layout'));from cached_fft import CachedLocator
sys.path.insert(0,str(P.parent/'scene-router'));from router import route
sys.path.insert(0,str(P.parent/'stage-visibility'));from gate import feats as stage_feats
sys.path.insert(0,str(P.parent/'training'));from private_still_predictor import load as private_load,to_features,forward,decode,FIELDS
sys.path.insert(0,str(W/'tft-vnext-train/ocr-resolution-robust'));from resolution_predictor import predict_native_crop as robust
sys.path.insert(0,str(W/'tft-vnext-train/ocr-level-closedset'));from level_predictor import predict_native_crop as closed_level
sys.path.insert(0,str(W/'tft-vnext-train/pretrained-ocr'));from probe import Reader,accept,value as pp_value
PROFILE_SHA='b2775cb79d180cc5498a068be227b56ed17f96a9bfea8055e275040aa307304e'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
@lru_cache(maxsize=1)
def load():
    q=P/'private/highres-profile.json';assert sha(q)==PROFILE_SHA;p=json.loads(q.read_text());d=P.parent/'native-layout/private';s=P.parent/'scene-router/private';v=P.parent/'stage-visibility/private';a=json.loads((d/'freeze.json').read_text());b=json.loads((s/'freeze.json').read_text());c=json.loads((v/'freeze.json').read_text());assert sha(d/'anchors.joblib')==a['sha256'];assert sha(s/'router-weights.joblib')==b['weights_sha256'];assert sha(v/'stage-visibility.joblib')==c['sha256'];return p,CachedLocator(joblib.load(d/'anchors.joblib')),joblib.load(s/'router-weights.joblib'),joblib.load(v/'stage-visibility.joblib')
@lru_cache(maxsize=1)
def pp_reader():return Reader()

def native_box(n,w=1280,h=720):return [max(0,round(n[0]*w)),max(0,round(n[1]*h)),min(w,round(n[2]*w)),min(h,round(n[3]*h))]
def canonical_box(n):return native_box(n,640,640)
def coverage(t,b):
    if b is None:return 0.
    i=max(0,min(t[2],b[2])-max(t[0],b[0]))*max(0,min(t[3],b[3])-max(t[1],b[1]));return i/max(1,(t[2]-t[0])*(t[3]-t[1]))
def prior(im,f):
    x,_=to_features(im,1.);p,t,thr=private_load(f);a,s=decode(forward(x[None,:],p)[0],FIELDS[f],t);raw=a[0];score=float(s[0]);v=raw if raw is not None and score>=thr else None
    if v is not None and f!='phase.round_raw':v=int(v)
    return {'value':v,'score':score,'reason':'candidate_only' if v is not None else 'abstained'}
def parse_gold(text):
    s=text.strip();
    # Complete grammar only; never accept a substring or drop unsupported digits/commas.
    if re.fullmatch(r'0|[1-9][0-9]{0,3}|[1-9],[0-9]{3}',s):return int(s.replace(',',''))
    return None

def pp_read(crop,f,views=2):
    reader=pp_reader();out=[];opts=[('raw',crop),('upscale2',crop.resize((crop.width*2,crop.height*2),Image.Resampling.LANCZOS))]
    if views>=3:
        z=ImageOps.autocontrast(ImageOps.grayscale(crop),cutoff=2);opts.append(('contrast',z.resize((z.width*3,z.height*3),Image.Resampling.LANCZOS).convert('RGB')))
    for tag,im in opts:
        s,p=reader.read(im);v=parse_gold(s) if f=='economy.gold' else pp_value(f,s);out.append({'view':tag,'value':v,'score':p,'full_token_valid':v is not None,'has_literal_comma':',' in s})
    v,p,reason=accept(out,.90,2);return {'value':v,'score':p,'reason':reason,'views':out}

def read_stage(im):
    a=robust(im,'phase.round_raw',1.);b=prior(im,'phase.round_raw');v=a['value'] if a['value'] is not None and a['value']==b['value'] else None
    return {'value':v,'score':min(a['score'],b['score']) if v is not None else None,'robust':a['value'],'prior':b['value'],'method':'two_sequence_agreement'}
def read_level(im):
    a=robust(im,'lobby.level',1.);b=closed_level(im,1.,private_model_path=W/'tft-vnext-train/ocr-level-closedset/private-real-level/level-closedset-PRIVATE-realtuned.npz');v=a['value'] if a['value'] is not None and a['value']==b['value'] else None
    return {'value':v,'score':min(a['score'],b['score']) if v is not None else None,'robust':a['value'],'closed_level':b['value'],'method':'robust_closed_agreement'}
def broad_gold_box(t,outer):
    # Generic width for up to four visible digits and comma. Preserve full token, not first 3 digits.
    a,b,c,d=t;cx=(a+c)//2;left=min(outer[0],cx-27);right=max(outer[2],cx+27,a+44);return (max(0,left),max(0,min(b,outer[1])-2),min(1280,right),min(720,max(d,outer[3])+2))
def read_gold(im,t,o):
    tight=im.crop(t);broad=im.crop(broad_gold_box(t,o));r=robust(tight,'economy.gold',1.);p=prior(tight,'economy.gold');a=pp_read(broad,'economy.gold',2);v=a['value'];valids={x['value'] for x in a['views'] if x['value'] is not None and x['score']>=.90}
    if v is not None and v>=1000:
        # Require complete consistent four-digit token in two native views, regardless of truncated sequence outputs.
        reason='complete_four_digit_pp_agreement'
    elif v is not None:reason='complete_small_token_pp_agreement'
    else:
        q=r['value'] if r['value'] is not None and r['value']==p['value'] else None
        # Even two agreeing 1-3 digit readers cannot authorize a partial token if full broad read is missing/conflicting.
        v=q if q is not None and valids=={q} else None;reason='broad_full_token_plus_sequence_agreement' if v is not None else 'withheld_full_token_not_confirmed'
    if any(x>=1000 for x in valids) and v is not None and v<1000:v=None;reason='withheld_possible_truncated_long_token'
    return {'value':v,'score':a['score'],'method':reason,'pp':a,'sequence_robust':r['value'],'sequence_prior':p['value'],'broad_roi':list(broad_gold_box(t,o))}

def predict(image:Image.Image,diagnostic_all_fields=False):
    t0=time.perf_counter_ns();p,anchor,sc,sv=load();image=image.convert('RGB')
    if image.size!=(1280,720):return {'status':'unsupported_viewport','fields':{f:{'value':None,'roi':None,'attempts':[]} for f in FIELDS},'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t0)/1e6}
    can=image.resize((640,640),Image.Resampling.BILINEAR);t1=time.perf_counter_ns();scene=route(sc['real'],sc['synthetic'],can,include_probe=False);stage_anchor=anchor.predict(can,'broad-diagnostic',fields=('phase.round_raw',))['phase.round_raw'];t2=time.perf_counter_ns();out={};attempts=[]
    for h in p['stage_hypotheses']:
        b=native_box(h['tight']);ob=canonical_box(h['outer']);tb=canonical_box(h['tight']);cov=coverage(tb,stage_anchor['diagnostic_roi']);vs=float(sv['clf'].predict_proba(stage_feats(can,ob)[None,:])[0,1]);eligible=bool((stage_anchor['roi'] is not None and cov>=.35) or vs>=sv['threshold']);r=read_stage(image.crop(b)) if eligible or diagnostic_all_fields else {'value':None,'reason':'stage_anchor_withheld'};attempts.append({'roi':b,'eligible':eligible,'anchor_coverage':cov,'stage_visibility_score':vs,'readback':r,'attempted':eligible or diagnostic_all_fields})
    # If eligible region had no sequence agreement, try pinned local PP only on best supported hypothesis (at most one).
    possible=[x for x in attempts if x['eligible']];chosen=max(possible,key=lambda z:(z['anchor_coverage'],z['stage_visibility_score'])) if possible else None
    if chosen is not None and not any(a['eligible'] and a['readback']['value'] is not None for a in attempts):
        z=pp_read(image.crop(chosen['roi']),'phase.round_raw',2);chosen['pp_fallback']=z
        if z['value'] is not None:chosen['readback']={'value':z['value'],'score':z['score'],'method':'local_pp_two_view_agreement'}
    good=[x for x in attempts if x['eligible'] and x['readback'].get('value') is not None];vals={x['readback']['value'] for x in good};win=max(good,key=lambda x:x['anchor_coverage']) if len(vals)==1 and good else None;out['phase.round_raw']={'value':win['readback']['value'] if win else None,'roi':win['roi'] if win else None,'reason':'stage_candidate_only' if win else 'stage_agreement_or_visibility_withheld','attempts':attempts,'accepted_game_state':None}
    t3=time.perf_counter_ns();pairs=[];bottom_ok=scene['scene']=='board_shop'
    for h in p['level_gold_paired_hypotheses']:
        lb=native_box(h['lobby.level']['tight']);gb=native_box(h['economy.gold']['tight']);go=native_box(h['economy.gold']['outer']);run=bottom_ok or diagnostic_all_fields
        l=read_level(image.crop(lb)) if run else {'value':None,'reason':'scene_withheld'};g=read_gold(image,gb,go) if run else {'value':None,'reason':'scene_withheld'};pairs.append({'lobby.level':{'roi':lb,'readback':l,'attempted':run},'economy.gold':{'roi':gb,'readback':g,'attempted':run},'eligible':bottom_ok and l['value'] is not None and g['value'] is not None})
    good=[x for x in pairs if x['eligible']];vals={(x['lobby.level']['readback']['value'],x['economy.gold']['readback']['value']) for x in good};w=good[0] if len(vals)==1 and good else None
    for f in ('lobby.level','economy.gold'):
        out[f]={'value':w[f]['readback']['value'] if w else None,'roi':w[f]['roi'] if w else None,'reason':'paired_candidate_only' if w else 'scene_or_pair_agreement_withheld','attempts':[x[f]|{'eligible':x['eligible']} for x in pairs],'accepted_game_state':None}
    t4=time.perf_counter_ns();return {'status':'research_candidate_only','fields':out,'viewport':[0,0,1280,720],'scene':scene['scene'],'scene_score':scene.get('score'),'stage_anchor':stage_anchor,'game_state':None,'elapsed_ms':(t4-t0)/1e6,'phase_ms':{'normalize':(t1-t0)/1e6,'scene_anchor':(t2-t1)/1e6,'stage_readback':(t3-t2)/1e6,'bottom_readback':(t4-t3)/1e6}}
