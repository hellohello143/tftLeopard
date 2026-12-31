"""Dim-source photometric proposal recovery for exact 640 HUD.
Separate frozen stage V3 base unchanged. Visible original source structure
and exact local source token corroboration mandatory. No guesses from XP,
other badges, or brightened scene alone. Research candidate only.
"""
from __future__ import annotations
import math,time
import numpy as np
from PIL import Image,ImageOps
import lowres_stage_track_candidate as base
import lowres_source_predictor as v2
import native_direct_predictor as shared
F=base.base.FIELDS

def exposure(im,fields):
    a=np.asarray(im.convert('RGB'),np.float32);g=a.mean(2);top=g[:35,205:360];bottom=g[282:316,85:365];p={'stage':float(np.quantile(top,.99)),'economy':float(np.quantile(bottom,.99))};plan={}
    for kind,needed in [('stage',F[0] in fields),('economy',any(f in fields for f in F[1:]))]:
        if needed and 25<=p[kind]<=145:
            plan[kind]=(min(3.5,max(1.25,185/p[kind])),min(4.,max(1.4,215/p[kind])))
    return a,p,plan

def brighter(a,plan,index):
    z=a.copy()
    if 'stage' in plan:z[:60]*=plan['stage'][index]
    if 'economy' in plan:z[260:]*=plan['economy'][index]
    return Image.fromarray(np.rint(np.clip(z,0,255)).astype(np.uint8))

def local_stretch(im,b):
    c=im.crop(b).convert('L');x=np.asarray(c,np.float32);lo,hi=np.quantile(x,[.06,.98]);
    if hi-lo<12:return None
    y=np.clip((x-lo)*220/max(1.,hi-lo)+18,0,255);return Image.fromarray(np.rint(y).astype(np.uint8))

def source_shape(im,b,f):
    c=local_stretch(im,b)
    if c is None:return False
    a=np.asarray(c);ink=a>=154;h,w=a.shape
    if h<3 or w<3 or not ink.any() or float(ink[:,0].mean())>.55 or float(ink[:,-1].mean())>.55:return False
    if f==F[0]:return base.dash_evidence(c) and not(b[1]==0 and ink[0].any())
    return bool(ink.sum()>=3 and float(ink.mean())<.76)

def source_pp(im,b,f):
    c=local_stretch(im,b)
    if c is None:return None
    a=shared.pp_fast(c.resize((c.width*2,c.height*2),Image.Resampling.BILINEAR),f,False);d=shared.pp_fast(c.resize((c.width*2,c.height*2),Image.Resampling.BICUBIC),f,False)
    v=a['value'] if a['value'] is not None and a['value']==d['value'] else None
    return {'value':v,'pp_views':[a,d],'pp_inferences':2}

def panel_origin_agreed(a,b,c):
    if not all(x.get('panel_eligible') for x in (b,c)):return False
    p=a.get('panel_geometry_source_origin_xy');q=b.get('panel_geometry_source_origin_xy');r=c.get('panel_geometry_source_origin_xy');
    if p is None or q is None or r is None:return False
    return abs(q[0]-r[0])<=6 and abs(q[1]-r[1])<=6 and all(abs(p[j]-q[j])<=t for j,t in enumerate((12,8))) and all(abs(p[j]-r[j])<=t for j,t in enumerate((12,8)))

def supporting_coin(z,v):
    for r in z['fields'][F[2]]['attempts']:
        if r.get('coin_roi') is not None and r.get('readback',{}).get('value')==v:return r['coin_roi']
    return None

def original_coin_support(im,coin,num):
    a=np.asarray(im.crop(coin).convert('RGB'),np.float32);b=np.asarray(im.crop(num).convert('RGB'),np.float32)
    if a.size==0 or b.size==0:return False
    def color(x):
        g=x.mean(2);lo,hi=np.quantile(g,[.1,.95]);m=g>=lo+.45*max(1,hi-lo)
        if m.sum()<3:return None
        r,g,b=x.transpose(2,0,1);return float((r-b)[m].mean()),float((g-b)[m].mean())
    x=color(a);y=color(b)
    return x is not None and y is not None and x[0]>=4 and x[1]>=3 and x[0]+x[1]-y[0]-y[1]>=5

def predict(im):
    t=time.perf_counter_ns();z=base.predict(im)
    if z['status']!='research_candidate_only':return z
    missing=[f for f,w in z['fields'].items() if w['value'] is None]
    if not missing:return z
    a,p,plan=exposure(im,missing);z['dim_exposure_audit']={'p99':p,'gain_plan':plan,'attempted':False}
    if not plan:return z
    aa=[base.predict(brighter(a,plan,k)) for k in (0,1)];z['dim_exposure_audit']['attempted']=True
    for f in missing:
        kind='stage' if f==F[0] else 'economy'
        if kind not in plan:continue
        dest=z['fields'][f];s=[x['fields'][f] for x in aa];v=s[0]['value'];b,c=s[0]['roi'],s[1]['roi'];record={'value':None,'source':'dim_exposure_original_pixel_verification','photometric_values':[x['value'] for x in s],'photometric_rois':[b,c],'attempted':True,'eligible':False,'readback':{'value':None,'pp_inferences':0}}
        if v is None or v!=s[1]['value'] or b is None or c is None:dest['attempts'].append(record);continue
        prior={q.get('readback',{}).get('value') for q in dest['attempts'] if q.get('readback',{}).get('value') is not None}
        if prior and prior!={v}:dest['attempts'].append(record);continue
        if v2.overlap(b,c)<.32:dest['attempts'].append(record);continue
        if f!=F[0] and not panel_origin_agreed(z,*aa):dest['attempts'].append(record);continue
        if not source_shape(im,b,f) or not source_shape(im,c,f):dest['attempts'].append(record);continue
        if f==F[2]:
            coins=[supporting_coin(q,v) for q in aa]
            if any(x is None for x in coins) or v2.overlap(coins[0],coins[1])<.30 or not all(original_coin_support(im,x,n) for x,n in zip(coins,(b,c))):dest['attempts'].append(record);continue
            record['original_coin_rois']=coins
        r=source_pp(im,b,f);q=source_pp(im,c,f) if c!=b else r
        record['readback']={'value':v if r and q and r['value']==q['value']==v else None,'original_source_views':[r,q],'pp_inferences':(r['pp_inferences'] if r else 0)+(q['pp_inferences'] if q and c!=b else 0)};record['roi']=b;record['eligible']=True;dest['attempts'].append(record)
        if record['readback']['value'] is not None:dest.update(value=v,roi=b,reason='agreed_exposure_views_and_original_source_complete_token')
    z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return z

def configure():base.configure();return predict
