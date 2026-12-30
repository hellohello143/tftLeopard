"""R2: source-bound rendered-derivative HUD research with bounded second views.

No cross-source/native generalization claim. Explicit own-shop gate; do not
infer hidden level or gold. Private geometry must be supplied separately.
"""
from __future__ import annotations
import time
from PIL import Image
import predict as old

def nearby_level_box(b, size):
    # Left adjacent level icon contaminates a symmetric guard. Grow only on
    # the side where an additional digit would appear; keep vertical context.
    x0,y0,x1,y1=b
    return [x0,max(0,y0-1),min(size[0],x1+max(4,round(.375*(x1-x0)))),min(size[1],y1+1)]

def numeric(im,b,f):
    x,y,X,Y=b
    if f=='lobby.level':
        guard=nearby_level_box(b,im.size)
    else:
        guard=[max(0,x-2),max(0,y-1),min(im.width,X+18),min(im.height,Y+1)]
    # Two distinct source windows, not two augmented copies of the tight
    # crop. OCR must read the same entire grammatical token with both.
    a=old.pp_fast(im.crop(b),f,False)
    g=old.pp_fast(im.crop(guard),f,False)
    value=a['value'] if a['value'] is not None and a['value']==g['value'] else None
    n=2
    if f=='economy.gold' and g['value'] is not None and g['value']>=1000:
        # A wider group containing 4 digits cannot become a short answer.
        # Explicit second scale confirms the wider whole token.
        long=old.pp_fast(im.crop(guard),f,True)
        value=long['value'] if long['value']==g['value'] else None
        n+=long['pp_inferences']
    return dict(value=value,roi=b,guard_roi=guard,pp_inferences=n,
                method='entire_token_dual_spatial_read',accepted_game_state=None)

def predict(im):
    start=time.perf_counter_ns()
    p,c=old.load(); im=im.convert('RGB')
    if list(im.size)!=p['dimensions']:
        return dict(status='unsupported_derivative_geometry',fields={f:dict(value=None,roi=None,attempted=False) for f in old.FIELDS},game_state=None)
    panel=old.panel_candidates(im)[0]; eligible=old.shop_visible(panel,c); fields={}
    stage='phase.round_raw'; b=p['fixed_boxes'][stage]; crop=im.crop(b)
    e=old.stage_location_evidence(crop)
    if e['eligible']:
        # Complete-stage read. For this source geometry use direct OCR, two
        # scales; previous fast prior is not attempted to save CPU.
        r=old.pp_fast(crop,stage,True)
    else:r=dict(value=None,pp_inferences=0)
    fields[stage]=dict(value=r['value'],roi=b,attempted=e['eligible'],readback=r)
    for f in ('lobby.level','economy.gold'):
        b=p['fixed_boxes'][f]
        r=numeric(im,b,f) if eligible else dict(value=None,pp_inferences=0)
        fields[f]=dict(value=r['value'],roi=b,attempted=eligible,readback=r)
    return dict(status='source_bound_derivative_candidate_only',fields=fields,panel_eligible=eligible,
                game_state=None,elapsed_ms=(time.perf_counter_ns()-start)/1e6)
