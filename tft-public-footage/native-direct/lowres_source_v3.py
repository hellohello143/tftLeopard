"""V3 for exact 640 source-raster HUD research. Separate from frozen V2/1280.
Only previous known development and generated stress variants used here.
Fallbacks never overwrite an existing independently guarded value.
"""
from __future__ import annotations
import time,re
import numpy as np
from PIL import Image
import lowres_source_predictor as v2
import native_direct_predictor as shared
import roi_panel_guarded_predictor as geometry
from coin_anchor_predictor import coin_token_pairs
import predictor_v2 as pp
FIELDS=v2.FIELDS

def level_rows(im,pan):
    px,py=[v//2 for v in pan['panel_origin_xy']];x0=max(0,px-4);x1=min(640,px+35);y0=max(0,py-12);y1=min(360,py+14)
    a=np.asarray(im.crop((x0,y0,x1,y1)),np.int16);g=a.mean(2);s=a.max(2)-a.min(2);mask=(g>=112)&(s<65);rs=np.flatnonzero(mask.sum(1)>=3);runs=[]
    for yy in rs:
        if not runs or yy-runs[-1][-1]>1:runs.append([])
        runs[-1].append(int(yy))
    out=[]
    for row in runs:
        if not 3<=len(row)<=9:continue
        top,bot=row[0],row[-1]+1;cols=np.flatnonzero(mask[top:bot].sum(0)>0);grp=[]
        for x in cols:
            if not grp or x-grp[-1][-1]>2:grp.append([])
            grp[-1].append(int(x))
        if len(grp)<2:continue
        start,end=grp[-1][0],grp[-1][-1]+1;left=grp[0][0];gap=start-grp[-2][-1]-1
        if not (1<=gap<=8 and 2<=end-start<=12 and 9<=start-left<=28 and 8<=start+x0-px<=30 and end+3<=mask.shape[1]):continue
        digit=[max(0,x0+start-1),max(0,y0+top-1),min(640,x0+end+1),min(360,y0+bot+1)];full=[max(0,x0+left-1),digit[1],digit[2],digit[3]]
        out.append((digit,full))
    return out

def label_value(im,full):
    c=im.crop(full);s,p=pp.pp_reader().read(c.resize((c.width*2,c.height*2),Image.Resampling.BILINEAR));m=re.fullmatch(r'lvl\.?\s*(11|10|[1-9])',s.strip(),re.I);return (int(m.group(1)) if m and p>=.85 else None,p)

def level_fallback(im,pan):
    out=[]
    for q,full in level_rows(im,pan):
        v=v2.local_views(im,q,FIELDS[1]);w,p=label_value(im,full)
        value=w if w is not None and v['value']==w else None
        out.append({'roi':q,'label_roi':full,'readback':{'value':value,'pp_inferences':v['pp_inferences']+1,'whole_label_value':w,'whole_label_score':p,'digit_views':v['views']},'source':'native_row_and_complete_level_label'})
    return out

def source_coin_support(im,q):
    # Independent validation at actual source pixels: the proposed coin box
    # must have its own plausible bright warm shape, not only interpolation.
    b=v2.original_box(q['coin_roi']);r=v2.original_box(q['roi']);w=b[2]-b[0];h=b[3]-b[1]
    if not(2<=w<=12 and 2<=h<=9 and b[2]<=r[0]+1 and 0<=r[0]-b[2]<=7):return False
    a=np.asarray(im.crop(b),np.int16);m=a.mean(2)>=92
    if m.sum()<3:return False
    red,green,blue=a.transpose(2,0,1);rb=float((red-blue)[m].mean());gb=float((green-blue)[m].mean())
    if rb<9 or gb<8:return False
    digit=np.asarray(im.crop(r),np.int16);dm=(digit.mean(2)>=110)&((digit.max(2)-digit.min(2))<65)
    if not dm.any():return False
    red,green,blue=digit.transpose(2,0,1)
    if rb+gb-float(((red-blue)+(green-blue))[dm].mean())<12:return False
    return True

def coin_fallback(im):
    normalized=im.resize((1280,720),Image.Resampling.BILINEAR);_,policy=shared.load();pan=geometry.panel_candidates_roi(normalized)[0]
    if not shared.panel_gate(pan,policy):return []
    ppairs=coin_token_pairs(normalized,pan)
    if len(ppairs)!=1:return []
    q=ppairs[0]
    if not source_coin_support(im,q):return []
    # Retain the earlier mandatory two complete spatial OCR reads; no value
    # can be accepted merely because a resized shape looks like a coin.
    a=shared.pp_fast(normalized.crop(q['roi']),FIELDS[2],False);b=shared.pp_fast(normalized.crop(q['guard_roi']),FIELDS[2],False)
    value=a['value'] if a['value'] is not None and a['value']==b['value'] else None
    return [{'roi':v2.original_box(q['roi']),'guard_roi':v2.original_box(q['guard_roi']),'coin_roi':v2.original_box(q['coin_roi']),'readback':{'value':value,'pp_inferences':2,'normalized_views':[a['value'],b['value']]},'source':'source_verified_normalized_complete_coin_fallback'}]

def predict(im):
    t=time.perf_counter_ns();out=v2.predict(im)
    if out['status']!='research_candidate_only' or not out['panel_eligible']:return out
    im=im.convert('RGB');pan={'panel_origin_xy':[2*v for v in out['panel_geometry_source_origin_xy']]}
    for f,fn in [(FIELDS[1],lambda:level_fallback(im,pan)),(FIELDS[2],lambda:coin_fallback(im))]:
        z=out['fields'][f]
        if z['value'] is not None:continue
        aa=fn();z['attempts'].extend(aa);w=v2.resolve(z['attempts'])
        if w is not None:z.update(value=w['readback']['value'],roi=w['roi'],reason=w['source'])
    out['source_profile']='exact_640x360_source_raster_v3';out['elapsed_ms']=(time.perf_counter_ns()-t)/1e6
    return out

def configure():v2.configure();return predict
