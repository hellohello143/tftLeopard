"""Explicit own-level semantic guard on exact640. Optional precision policy.
Never admit numeric label alone or infer from XP, rank, badges or unknown
language. Applies to existing admissions and previously withheld values.
"""
from __future__ import annotations
import time,unicodedata,re
from PIL import Image
import lowres_localized_level_candidate as loc
import lowres_source_v3 as v3
import lowres_source_v31 as v31
import lowres_source_predictor as v2
import predictor_v2 as pp
import lowres_level_prefix_glyphs as glyph
base=loc.base;F=loc.F
# Single-character localized rank/grade markers are semantically ambiguous.
# Require complete known level vocabulary, not arbitrary isolated Han glyph.
PREFIXES=tuple(x for x in loc.PREFIXES if x not in ('級','级','級別','级别'))

def parse_label(s):
    q=unicodedata.normalize('NFKC',s).strip().casefold()
    p=re.fullmatch(r'('+'|'.join(map(re.escape,PREFIXES))+r')\.?\s*(11|10|[1-9])',q)
    return (p.group(1),int(p.group(2))) if p else None

def whole_label(im,full):
    c=im.crop(full);views=[]
    for m in (Image.Resampling.BILINEAR,Image.Resampling.NEAREST,Image.Resampling.BICUBIC):
        s,p=pp.pp_reader().read(c.resize((c.width*2,c.height*2),m));a=parse_label(s)
        views.append({'prefix':a[0] if a else None,'value':a[1] if a else None,'score':p})
        known={(o['prefix'],o['value']) for o in views if o['value'] is not None}
        good=[(o['prefix'],o['value']) for o in views if o['value'] is not None and o['score']>=.85]
        if len(known)>1:return None,views
        if len(good)>=2 and len(known)==1:return good[0],views
    return None,views

def predict(im):
    t=time.perf_counter_ns();z=base.predict(im)
    if z['status']!='research_candidate_only' or not z.get('panel_eligible'):return z
    o=z['fields'][F];prior=o['value'];pan=z['panel_geometry_source_origin_xy'];raw=v3.level_rows(im,{'panel_origin_xy':[2*v for v in pan]})+loc.source_rows(im,pan);seen=set();valid=set();attempts=[]
    for d,full in raw:
        p=tuple(d+full)
        if p in seen:continue
        seen.add(p);semantic,labels=whole_label(im,full)
        k={'roi':d,'label_roi':full,'source':'explicit_own_level_prefix_and_source_complete_digit','readback':{'value':None,'whole_label_views':labels,'pp_inferences':len(labels)}}
        if semantic is None:
            # One reliable, complete known lexical view may be supplemented
            # only by an independent finite shape match for the EXACT same
            # prefix, not unsupported-language recognition or a bare digit.
            known={(a['prefix'],a['value']) for a in labels if a['value'] is not None}
            high={(a['prefix'],a['value']) for a in labels if a['value'] is not None and a['score']>=.85}
            if len(known)==1 and len(high)==1 and d[0]-full[0]>=3:
                a=next(iter(high));q=(full[0],full[1],d[0],full[3]);g,gv=glyph.glyph_read(im.crop(q))
                k['readback']['independent_prefix_glyph_views']=gv
                if g is not None and unicodedata.normalize('NFKC',g).casefold().rstrip('.')==a[0]:semantic=a
        if semantic is not None:
            v,b,views=v31.rescue_digit(im,d);k['roi']=b;k['readback']['digit_views']=views;k['readback']['pp_inferences']+=len(views)
            if v is not None and semantic[1]==v:k['readback']['value']=v;valid.add(v)
        attempts.append(k)
    o['attempts'].extend(attempts)
    # Admission is independent of old numeric prediction; old valid candidate
    # cannot be overwritten on conflict. Unknown locale or no complete source
    # label means unavailable rather than a guess.
    if len(valid)==1 and (prior is None or prior in valid):
        v=next(iter(valid));a=next(q for q in attempts if q['readback']['value']==v);o.update(value=v,roi=a['roi'],reason='explicit_own_level_prefix_and_source_complete_digit')
    else:o.update(value=None,roi=None,reason='semantic_label_unavailable_or_conflicting')
    z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return z

def configure():base.configure();return predict
