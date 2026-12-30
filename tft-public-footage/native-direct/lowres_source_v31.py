"""V3.1 bounded source-digit context rescue; same V3 coin guard and V2 stage.
Previously identified low-resolution development numeral remains incomplete
when interpolation erases edge pixels. A second complete source crop may
rescue an unavailable view, never override contradictory valid digits.
"""
from __future__ import annotations
import re,time
from PIL import Image
import lowres_source_predictor as v2
import lowres_source_v3 as v3
import predictor_v2 as pp
FIELDS=v2.FIELDS

def label_read(im,roi,mode):
    c=im.crop(roi);s,p=pp.pp_reader().read(c.resize((c.width*2,c.height*2),mode));m=re.fullmatch(r'lvl\.?\s*(11|10|[1-9])',s.strip(),re.I)
    return {'raw_value':int(m.group(1)) if m else None,'score':p}

def rescue_digit(im,q):
    a=v2.local_views(im,q,FIELDS[1]);views=a['views'];v=a['value'];b=q
    if v is None:
        # Source row already has complete token boundaries. A one-original-
        # pixel enlargement may restore antialiasing/context without dropping
        # any ink. Conflicting reliable views remain conflicts, not misses.
        first={x['value'] for x in views if x['value'] is not None}
        if len(first)<=1:
            enlarged=v2.enlarged(q,1,1);alt=v2.local_views(im,enlarged,FIELDS[1]);views=views+alt['views'];vals={x['value'] for x in views if x['value'] is not None}
            if alt['value'] is not None and len(vals)==1:v=alt['value'];b=enlarged
    return v,b,views

def level_fallback(im,pan):
    out=[]
    for q,full in v3.level_rows(im,pan):
        v,b,views=rescue_digit(im,q)
        if v is None:
            out.append({'roi':q,'label_roi':full,'readback':{'value':None,'pp_inferences':len(views),'digit_views':views},'source':'bounded_source_level_context_rescue'});continue
        a=label_read(im,full,Image.Resampling.BILINEAR);labels=[a]
        if a['raw_value'] is None or a['score']<.85:labels.append(label_read(im,full,Image.Resampling.NEAREST))
        known={x['raw_value'] for x in labels if x['raw_value'] is not None};valid=any(x['raw_value']==v and x['score']>=.85 for x in labels)
        value=v if known=={v} and valid else None
        out.append({'roi':b,'label_roi':full,'readback':{'value':value,'pp_inferences':len(views)+len(labels),'whole_label_views':labels,'digit_views':views},'source':'bounded_source_level_context_rescue'})
    return out

def predict(im):
    t=time.perf_counter_ns();out=v2.predict(im)
    if out['status']!='research_candidate_only' or not out['panel_eligible']:return out
    im=im.convert('RGB');pan={'panel_origin_xy':[2*v for v in out['panel_geometry_source_origin_xy']]}
    for f,fn in [(FIELDS[1],lambda:level_fallback(im,pan)),(FIELDS[2],lambda:v3.coin_fallback(im))]:
        z=out['fields'][f]
        if z['value'] is not None:continue
        aa=fn();z['attempts'].extend(aa);w=v2.resolve(z['attempts'])
        if w is not None:z.update(value=w['readback']['value'],roi=w['roi'],reason=w['source'])
    out['source_profile']='exact_640x360_source_raster_v31';out['elapsed_ms']=(time.perf_counter_ns()-t)/1e6
    return out

def configure():v2.configure();return predict
