"""Experimental locale-aware source640 level rescue; no implicit translation,
numeric substring, XP fraction, or avatar substitution. Existing outputs exact.
"""
from __future__ import annotations
import re,time,unicodedata
import numpy as np
from PIL import Image
import lowres_stage_track_candidate as base
import lowres_source_predictor as v2
import lowres_source_v31 as v31
import predictor_v2 as pp
F=base.base.FIELDS[1]

# Deliberately finite lexical whole-label families. The pinned OCR vocabulary
# does not contain Katakana, Hangul or Cyrillic. Those remain unsupported
# unless a separately validated original-source glyph reader is available.
PREFIXES=('lvl','lv','level','等級','等级','級別','级别','級','级','niveau','niv','nível','nivel','stufe','livello','liv','seviye')
def parse_label(s):
    q=unicodedata.normalize('NFKC',s).strip().casefold()
    p=re.fullmatch(r'('+'|'.join(map(re.escape,PREFIXES))+r')\.?\s*(11|10|[1-9])',q)
    return (p.group(1),int(p.group(2))) if p else None

def source_rows(im,pan):
    x,y=pan;x0=max(0,x-6);x1=min(640,x+54);y0=max(0,y-13);y1=min(360,y+13)
    a=np.asarray(im.crop((x0,y0,x1,y1)),np.int16);g=a.mean(2);s=a.max(2)-a.min(2)
    mask=(g>=108)&(s<65);rs=np.flatnonzero(mask.sum(1)>=3);runs=[]
    for yy in rs:
        if not runs or yy-runs[-1][-1]>1:runs.append([])
        runs[-1].append(int(yy))
    out=[]
    for row in runs:
        if not 3<=len(row)<=10:continue
        t,b=row[0],row[-1]+1;cols=np.flatnonzero(mask[t:b].any(0));groups=[]
        for c in cols:
            if not groups or c-groups[-1][-1]>2:groups.append([])
            groups[-1].append(int(c))
        if len(groups)<2:continue
        l,R=groups[0][0],groups[-1][-1]+1
        if R+3>=mask.shape[1] or mask[t:b,R:R+3].any() or l<1:continue
        for j in range(max(1,len(groups)-2),len(groups)):
            L=groups[j][0];prev=groups[j-1][-1];gap=L-prev-1
            if not(1<=gap<=8 and 2<=R-L<=12 and 5<=L-l<=39 and 6<=L+x0-x<=42):continue
            digit=[x0+L-1,y0+t-1,x0+R+1,y0+b+1];full=[x0+l-1,digit[1],digit[2],digit[3]]
            out.append((digit,full))
    return out

def lexical(im,b):
    c=im.crop(b)
    a=[]
    for r in (Image.Resampling.BILINEAR,Image.Resampling.BICUBIC):
        s,p=pp.pp_reader().read(c.resize((c.width*2,c.height*2),r));m=parse_label(s)
        a.append({'prefix':m[0] if m else None,'value':m[1] if m else None,'score':p})
    vals={(x['prefix'],x['value']) for x in a if x['value'] is not None}
    z=next(iter(vals)) if len(vals)==1 and all(x['value'] is not None and x['score']>=.85 for x in a) else None
    return z,a

def predict(im):
    t=time.perf_counter_ns();out=base.predict(im)
    if out['status']!='research_candidate_only' or not out.get('panel_eligible') or out['fields'][F]['value'] is not None:return out
    o=out['fields'][F];prior={a.get('readback',{}).get('value') for a in o['attempts'] if a.get('readback',{}).get('value') is not None}
    attempts=[]
    for q,full in source_rows(im,out['panel_geometry_source_origin_xy']):
        v,b,views=v31.rescue_digit(im,q)
        if v is None:continue
        lexical_value,labels=lexical(im,full)
        val=v if lexical_value is not None and lexical_value[1]==v and (not prior or prior=={v}) else None
        attempts.append({'roi':b,'label_roi':full,'source':'full_localized_label_and_complete_digit_views','readback':{'value':val,'pp_inferences':len(views)+len(labels),'digit_views':views,'locale_label_views':labels}})
    o['attempts'].extend(attempts)
    winner=v2.resolve(o['attempts'])
    if winner is not None:o.update(value=winner['readback']['value'],roi=winner['roi'],reason=winner['source'])
    out['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return out

def configure():base.configure();return predict
