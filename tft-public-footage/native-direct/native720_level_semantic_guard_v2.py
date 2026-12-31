"""Explicit native HP/XP/rank-disambiguated own-level semantic precision
candidate. Exact 1280 source only; no nominal source re-scaling."""
from __future__ import annotations
import time
import numpy as np
from PIL import Image
import native720_stage_track_fallback as base
import native_direct_predictor as shared
import predictor_v2 as pp
from lowres_level_semantic_guard_v2 import v3,loc
from lowres_level_semantic_guard import parse_label
F=shared.FIELDS[1]
def rows(im,pan):
    x,y=pan;x0=max(0,x-12);x1=min(1280,x+108);y0=max(0,y-26);y1=min(720,y+26)
    a=np.asarray(im.crop((x0,y0,x1,y1)).convert('RGB'),np.int16);g=a.mean(2);s=a.max(2)-a.min(2);mask=(g>=112)&(s<65);rs=np.flatnonzero(mask.sum(1)>=5);runs=[]
    for yy in rs:
        if not runs or yy-runs[-1][-1]>1:runs.append([])
        runs[-1].append(int(yy))
    out=[]
    for row in runs:
        if not 6<=len(row)<=20:continue
        t,b=row[0],row[-1]+1;cols=np.flatnonzero(mask[t:b].any(0));groups=[]
        for c in cols:
            if not groups or c-groups[-1][-1]>4:groups.append([])
            groups[-1].append(int(c))
        if len(groups)<2:continue
        l,R=groups[0][0],groups[-1][-1]+1
        if R+6>=mask.shape[1] or mask[t:b,R:R+6].any() or l<1:continue
        for j in range(max(1,len(groups)-2),len(groups)):
            L=groups[j][0];prev=groups[j-1][-1];gap=L-prev-1
            if not(1<=gap<=16 and 3<=R-L<=24 and 10<=L-l<=78 and 12<=L+x0-x<=84):continue
            digit=[x0+L-2,y0+t-2,x0+R+2,y0+b+2];full=[x0+l-2,digit[1],digit[2],digit[3]]
            out.append((digit,full))
    return out
def lexical(im,full):
    c=im.crop(full);views=[]
    for img in (c,c.resize((c.width*2,c.height*2),Image.Resampling.BICUBIC),c.resize((c.width*2,c.height*2),Image.Resampling.NEAREST)):
        s,p=pp.pp_reader().read(img);m=parse_label(s);views.append({'prefix':m[0] if m else None,'value':m[1] if m else None,'score':p})
        z={(q['prefix'],q['value']) for q in views if q['value'] is not None};good=[(q['prefix'],q['value']) for q in views if q['value'] is not None and q['score']>=.85]
        if len(z)>1:return None,views
        if len(good)>=2 and len(z)==1:return good[0],views
    return None,views
def predict(im):
    t=time.perf_counter_ns();o=base.predict(im)
    if o['status']!='research_candidate_only' or not o.get('panel_eligible'):return o
    z=o['fields'][F];prior=z['value'];attempts=[];valid=set()
    pan=o['panel_geometry_evidence']['panel_origin_xy']
    # Project geometry hypotheses from the downsampled source only, then
    # map complete crop extents back to original pixels for all OCR and
    # original dark margins. This is not resized screenshot inference.
    sm=im.resize((640,360),Image.Resampling.LANCZOS)
    projected=v3.level_rows(sm,{'panel_origin_xy':pan})+loc.source_rows(sm,tuple(x//2 for x in pan))
    hypotheses=rows(im,pan)+[([2*v for v in d],[2*v for v in b]) for d,b in projected];seen=set()
    for digit,whole in hypotheses:
        key=tuple(digit+whole)
        if key in seen:continue
        seen.add(key)
        dc=np.asarray(im.crop(digit).convert('RGB'),np.int16);wc=np.asarray(im.crop(whole).convert('RGB'),np.int16)
        if min(dc.shape[:2])<3 or min(wc.shape[:2])<3:continue
        dm=(dc.mean(2)>112)&((dc.max(2)-dc.min(2))<65);wm=(wc.mean(2)>112)&((wc.max(2)-wc.min(2))<65)
        if not dm.any() or not wm.any() or not np.any(~wm):continue
        # Independent original-source margin: whole label and digit must
        # not touch crop top/bottom or right at bright ink threshold.
        if dm[:, -1].any() or wm[:, -1].any() or dm[0,:].any() or dm[-1,:].any():continue
        q,a=lexical(im,whole);r={'roi':digit,'label_roi':whole,'source':'native_explicit_level_semantics','readback':{'value':None,'label_views':a,'pp_inferences':len(a)},'eligible':True,'attempted':True}
        if q is not None:
            # Whole source lexical and separately complete native digit crop.
            # No parsed substring or numeric prediction after label conflict.
            c=im.crop(digit);b=shared.pp_fast(c,F,True);r['readback']['digit_readback']=b;r['readback']['pp_inferences']+=b['pp_inferences']
            if b['value']==q[1]:r['readback']['value']=q[1];valid.add(q[1])
        attempts.append(r)
    z['attempts'].extend(attempts)
    if len(valid)==1 and (prior is None or prior in valid):
        v=next(iter(valid));b=next(q for q in attempts if q['readback']['value']==v);z.update(value=v,roi=b['roi'],reason='native_explicit_level_semantics')
    else:z.update(value=None,roi=None,reason='native_level_semantics_withheld')
    o['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return o
def configure():base.configure();return predict
