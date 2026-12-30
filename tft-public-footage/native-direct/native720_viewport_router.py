"""Research-only complete high-quality 16:9 viewport routing, source coordinates.
Existing native V3.7 model unchanged. Explicit metadata viewports or conservative
centered uniform matte geometry only. No inferred arbitrary desktop crop.
"""
from __future__ import annotations
import math,time
import numpy as np
from PIL import Image
import stage_crosscheck_predictor as native
from compact_pp_worker import configure_dedicated_worker
F=('phase.round_raw','lobby.level','economy.gold')
MIN_W,MIN_H=1280,720

def aspect_ok(w,h):return w>=MIN_W and h>=MIN_H and abs(w*9-h*16)<=16

def dark_uniform(a,axis):
    # Fast sampled edge test; accepted matte strips are separately checked
    # at the original full source resolution, never on resized pixels.
    lo=a.min(axis=axis).astype(np.int16);hi=a.max(axis=axis).astype(np.int16)
    # Opposite a dark in-game strip, the exterior matte must retain its
    # own spatial color. Stop when the boundary changes into another dark
    # shade rather than merging both unrelated regions.
    return (hi<=40)&((hi-lo)<=12)&(np.abs(lo-lo[0])<=4)&(np.abs(hi-hi[0])<=4)

def leading(v):
    q=np.flatnonzero(~v);return int(q[0]) if len(q) else len(v)

def matte_rect(im):
    w,h=im.size;a=np.asarray(im.convert('RGB'));yc=max(1,math.ceil(h*.28));xc=max(1,math.ceil(w*.28));
    top=leading(dark_uniform(a[:yc,::4,:],(1,2)));bottom=leading(dark_uniform(a[-yc:,::4,:][::-1],(1,2)));left=leading(dark_uniform(a[::4,:xc,:],(0,2)));right=leading(dark_uniform(a[::4,-xc:,:][:,::-1],(0,2)))
    # Don't interpret single codec-edge rows/columns as viewports.
    ty=max(8,round(h*.012));tx=max(8,round(w*.012));top=top if top>=ty else 0;bottom=bottom if bottom>=ty else 0;left=left if left>=tx else 0;right=right if right>=tx else 0
    if not any((top,bottom,left,right)):return ([0,0,w,h],None)
    if top>=yc or bottom>=yc or left>=xc or right>=xc:return (None,'matte_extent_unresolved')
    if (bool(top)!=bool(bottom) or abs(top-bottom)>max(3,round(h*.008)) or bool(left)!=bool(right) or abs(left-right)>max(3,round(w*.008))):return (None,'asymmetric_matte_or_displaced_viewport')
    # Verify every actual source pixel in the proposed matte strips. A
    # toolbar, taskbar or other colored/variable content is not uniform matte.
    for z in [a[:top] if top else None,a[h-bottom:] if bottom else None,a[:, :left] if left else None,a[:,w-right:] if right else None]:
        if z is None:continue
        if int(z.max())>40 or int(z.max())-int(z.min())>12:return (None,'source_matte_not_uniform')
    # Require actual contrast transition near the inner boundary; a wholly
    # dark scene or accidental narrow content cannot certify a full viewport.
    x,y,X,Y=left,top,w-right,h-bottom;inner=a[y:Y,x:X];
    if not inner.size:return(None,'empty_viewport')
    def visible_boundary(z):return int(z.max())>=52 and float(np.mean(z.max(2)>40))>=.10
    if top and (not visible_boundary(inner[:min(8,inner.shape[0])]) or not visible_boundary(inner[-min(8,inner.shape[0]):])):return(None,'matte_inner_transition_uncertain')
    if left and (not visible_boundary(inner[:,:min(8,inner.shape[1])]) or not visible_boundary(inner[:,-min(8,inner.shape[1]):])):return(None,'matte_inner_transition_uncertain')
    return ([x,y,X,Y],None)

def route(im,declared_viewport=None):
    w,h=im.size
    if w<MIN_W or h<MIN_H or w*h>12_000_000:return {'eligible':False,'reason':'source_raster_outside_high_quality_bounds','source_size':[w,h]}
    if declared_viewport is not None:
        if len(declared_viewport)!=4 or any(type(v) is not int for v in declared_viewport):return {'eligible':False,'reason':'invalid_declared_viewport','source_size':[w,h]}
        x,y,X,Y=declared_viewport
        if not (0<=x<X<=w and 0<=y<Y<=h and aspect_ok(X-x,Y-y)):return {'eligible':False,'reason':'invalid_declared_complete_high_quality_viewport','source_size':[w,h]}
        q=list(declared_viewport);reason='declared_source_viewport_not_automatic'
    else:
        q,err=matte_rect(im)
        if err:return {'eligible':False,'reason':err,'source_size':[w,h]}
        x,y,X,Y=q
        if not aspect_ok(X-x,Y-y):return {'eligible':False,'reason':'viewport_aspect_or_quality_unsupported','source_size':[w,h]}
        reason='complete_source_raster_aspect' if q==[0,0,w,h] else 'symmetric_uniform_matte_viewport'
    return {'eligible':True,'reason':reason,'source_size':[w,h],'source_viewport_xyxy':q,'normalized_viewport_xyxy':[0,0,1280,720],'exact_1280_pixels':(q[2]-q[0],q[3]-q[1])==(1280,720)}

def source_box(b,viewport):
    if b is None:return None
    x,y,X,Y=viewport;w=X-x;h=Y-y
    if not(len(b)==4 and 0<=b[0]<b[2]<=1280 and 0<=b[1]<b[3]<=720):raise ValueError('invalid normalized evidence box')
    return [x+math.floor(b[0]*w/1280),y+math.floor(b[1]*h/720),x+math.ceil(b[2]*w/1280),y+math.ceil(b[3]*h/720)]

def empty(reason,route_info,t):
    return {'status':'unsupported_source_viewport','source_route':route_info,'fields':{f:{'value':None,'roi':None,'reason':reason,'attempts':[],'accepted_game_state':None} for f in F},'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t)/1e6}

def predict_with(im,fn,declared_viewport=None):
    t=time.perf_counter_ns();r=route(im,declared_viewport)
    if not r['eligible']:return empty(r['reason'],r,t)
    vp=r['source_viewport_xyxy'];inner=im.crop(vp).convert('RGB');norm=inner if r['exact_1280_pixels'] else inner.resize((1280,720),Image.Resampling.LANCZOS);z=fn(norm);assert z['status']=='research_candidate_only'
    fields={}
    for f,a in z['fields'].items():
        # The entire original normalized attempt remains explicitly scoped;
        # only exposed source-level ROI uses the calibrated affine mapping.
        aa=[]
        for e in a['attempts']:
            b=e.get('roi');aa.append({'source_roi_xyxy':source_box(b,vp) if b is not None else None,'normalized_evidence':e})
        fields[f]={'value':a['value'],'roi':source_box(a['roi'],vp),'reason':a['reason'],'attempts':aa,'normalized_roi_xyxy':a['roi'],'accepted_game_state':None}
    return {'status':'research_candidate_only','source_route':r,'fields':fields,'normalized_model_output':{k:v for k,v in z.items() if k not in ('elapsed_ms','phase_ms')},'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t)/1e6}

def predict(im,declared_viewport=None):return predict_with(im,native.predict,declared_viewport)
def configure():
    configure_dedicated_worker();return predict
