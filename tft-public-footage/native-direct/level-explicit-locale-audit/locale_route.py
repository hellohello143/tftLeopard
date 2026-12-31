"""Optional explicit source-locale route around frozen own-level semantic guard.
No model loading or source-language inference; caller must independently establish
and bind locale metadata, which this component cannot authenticate by itself.
"""
import hashlib,sys,time
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
import lowres_level_semantic_guard_v2 as original
SCHEMA='independently_established_source_locale_v1'
JA='ja_JP'
F=original.F
REASON='known_ja_source_locale_with_complete_digit'
def rgb_digest(im):
    if im.mode!='RGB' or im.size!=(640,360):raise ValueError('exact source raster required')
    return hashlib.sha256(b'RGB:640x360\0'+im.tobytes()).hexdigest()
def eligible(im,evidence):
    if not isinstance(evidence,dict) or set(evidence)!={'schema','locale','rgb_sha256'}:return False
    if evidence['schema']!=SCHEMA or evidence['locale']!=JA or im.mode!='RGB' or im.size!=(640,360):return False
    return evidence['rgb_sha256']==rgb_digest(im)
def parse_ja(s):
    # Exact finite Japanese wordform; other recognized labels remain explicit
    # conflicts, not aliases. Shared canonical parser is immutable.
    import re,unicodedata
    q=unicodedata.normalize('NFKC',s).strip()
    m=re.fullmatch(r'レベル\s*(11|10|[1-9])',q)
    return ('レベル',int(m.group(1))) if m else original.parse_label(s)
def lexical(im,full,reader):
    c=im.crop(full);views=[]
    for resample in (Image.Resampling.BILINEAR,Image.Resampling.NEAREST,Image.Resampling.BICUBIC):
        t,p=reader.read(c.resize((c.width*2,c.height*2),resample));x=parse_ja(t);views.append({'prefix':x[0] if x else None,'value':x[1] if x else None,'score':p})
    vals={(v['prefix'],v['value']) for v in views if v['value'] is not None};good=[(v['prefix'],v['value']) for v in views if v['prefix']=='レベル' and v['score']>=.85]
    return (good[0] if len(good)>=2 and len(vals)==1 else None),views

def choose(valid,prior):
    return next(iter(valid)) if len(valid)==1 and (prior is None or prior in valid) else None
def predict(im,evidence,reader):
    start=time.perf_counter_ns()
    audit={'route':'original','v5_lexical_reads':0,'digit_attempts':0,'candidate_rows':0}
    if not eligible(im,evidence):
        return original.predict(im),audit
    audit['route']='known_ja';z=original.base.predict(im)
    if z['status']!='research_candidate_only' or not z.get('panel_eligible'):return z,audit
    o=z['fields'][F];prior=o['value'];pan=z['panel_geometry_source_origin_xy']
    rows=original.v3.level_rows(im,{'panel_origin_xy':[2*v for v in pan]})+original.loc.source_rows(im,pan)
    seen=set();valid=set();attempts=[]
    for d,full in rows:
        k=tuple(d+full)
        if k in seen:continue
        seen.add(k);audit['candidate_rows']+=1
        sem,views=lexical(im,full,reader);audit['v5_lexical_reads']+=len(views)
        a={'roi':d,'label_roi':full,'source':REASON,'readback':{'value':None,'whole_label_views':views,'pp_inferences':len(views)}}
        if sem is not None:
            v,b,ds=original.v31.rescue_digit(im,d);audit['digit_attempts']+=1;a['roi']=b;a['readback']['digit_views']=ds;a['readback']['pp_inferences']+=len(ds)
            if v is not None and sem[1]==v:a['readback']['value']=v;valid.add(v)
        attempts.append(a)
    o['attempts'].extend(attempts);v=choose(valid,prior)
    if v is None:o.update(value=None,roi=None,reason='known_ja_semantic_label_unavailable_or_conflicting')
    else:
        a=next(a for a in attempts if a['readback']['value']==v);o.update(value=v,roi=a['roi'],reason=REASON)
    z['elapsed_ms']=(time.perf_counter_ns()-start)/1e6
    return z,audit
