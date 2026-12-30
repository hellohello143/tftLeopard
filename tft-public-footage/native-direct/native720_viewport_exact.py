"""Exact-compute viewport route, direct edge strips only when necessary.
Same V2 conservative automatic/declared geometry decisions and source boxes.
Explicit stage-track backend; existing V3.7/V3.8/viewport modules unchanged.
"""
from __future__ import annotations
import math,time
import numpy as np
from PIL import Image
import native720_viewport_router as vp
import native720_stage_track_fallback as track
F=vp.F

def rgb_crop(im,b):
    z=im.crop(b);return z if z.mode=='RGB' else z.convert('RGB')

def edge_probe(im,side,n,maxdepth):
    """Equivalent leading dark-uniform rows/cols; stop before deeper crop
    when original algorithm would discard sub-threshold outer extent."""
    w,h=im.size
    def scan(depth):
        if side=='top':a=np.asarray(rgb_crop(im,(0,0,w,depth)))[:,::4,:];axis=(1,2)
        elif side=='bottom':a=np.asarray(rgb_crop(im,(0,h-depth,w,h)))[::-1,::4,:];axis=(1,2)
        elif side=='left':a=np.asarray(rgb_crop(im,(0,0,depth,h)))[::4,:,:];axis=(0,2)
        else:a=np.asarray(rgb_crop(im,(w-depth,0,w,h)))[::4,::-1,:];axis=(0,2)
        return vp.leading(vp.dark_uniform(a,axis))
    first=scan(min(n,maxdepth))
    if first<n or n>=maxdepth:return first
    return scan(maxdepth)

def uniform_strip(im,b):
    e=rgb_crop(im,b).getextrema();lo=min(q[0] for q in e);hi=max(q[1] for q in e);return hi<=40 and hi-lo<=12

def visible_boundary(im,b):
    a=np.asarray(rgb_crop(im,b));return int(a.max())>=52 and float(np.mean(a.max(2)>40))>=.10

def matte_rect_fast(im):
    w,h=im.size;yc=max(1,math.ceil(h*.28));xc=max(1,math.ceil(w*.28));ty=max(8,round(h*.012));tx=max(8,round(w*.012))
    top=edge_probe(im,'top',ty,yc);bottom=edge_probe(im,'bottom',ty,yc);left=edge_probe(im,'left',tx,xc);right=edge_probe(im,'right',tx,xc)
    top=top if top>=ty else 0;bottom=bottom if bottom>=ty else 0;left=left if left>=tx else 0;right=right if right>=tx else 0
    if not any((top,bottom,left,right)):return ([0,0,w,h],None)
    if top>=yc or bottom>=yc or left>=xc or right>=xc:return (None,'matte_extent_unresolved')
    if (bool(top)!=bool(bottom) or abs(top-bottom)>max(3,round(h*.008)) or bool(left)!=bool(right) or abs(left-right)>max(3,round(w*.008))):return (None,'asymmetric_matte_or_displaced_viewport')
    boxes=[(0,0,w,top) if top else None,(0,h-bottom,w,h) if bottom else None,(0,0,left,h) if left else None,(w-right,0,w,h) if right else None]
    for b in boxes:
        if b is not None and not uniform_strip(im,b):return (None,'source_matte_not_uniform')
    x,y,X,Y=left,top,w-right,h-bottom
    if not(0<=x<X<=w and 0<=y<Y<=h):return(None,'empty_viewport')
    if top and (not visible_boundary(im,(x,y,X,min(Y,y+8))) or not visible_boundary(im,(x,max(y,Y-8),X,Y))):return(None,'matte_inner_transition_uncertain')
    if left and (not visible_boundary(im,(x,y,min(X,x+8),Y)) or not visible_boundary(im,(max(x,X-8),y,X,Y))):return(None,'matte_inner_transition_uncertain')
    return ([x,y,X,Y],None)

def route(im,declared_viewport=None):
    w,h=im.size
    if w<vp.MIN_W or h<vp.MIN_H or w*h>12_000_000 or declared_viewport is not None:return vp.route(im,declared_viewport)
    q,err=matte_rect_fast(im)
    if err:return {'eligible':False,'reason':err,'source_size':[w,h]}
    x,y,X,Y=q
    if not vp.aspect_ok(X-x,Y-y):return {'eligible':False,'reason':'viewport_aspect_or_quality_unsupported','source_size':[w,h]}
    return {'eligible':True,'reason':'complete_source_raster_aspect' if q==[0,0,w,h] else 'symmetric_uniform_matte_viewport','source_size':[w,h],'source_viewport_xyxy':q,'normalized_viewport_xyxy':[0,0,1280,720],'exact_1280_pixels':(q[2]-q[0],q[3]-q[1])==(1280,720)}

def predict_with(im,fn,declared_viewport=None):
    t=time.perf_counter_ns();r=route(im,declared_viewport)
    if not r['eligible']:return vp.empty(r['reason'],r,t)
    q=r['source_viewport_xyxy'];inner=im if q==[0,0,im.width,im.height] and im.mode=='RGB' else rgb_crop(im,q);norm=inner if r['exact_1280_pixels'] else inner.resize((1280,720),Image.Resampling.LANCZOS);z=fn(norm);assert z['status']=='research_candidate_only';fields={}
    for f,a in z['fields'].items():
        aa=[]
        for e in a['attempts']:
            b=e.get('roi');aa.append({'source_roi_xyxy':vp.source_box(b,q) if b is not None else None,'normalized_evidence':e})
        fields[f]={'value':a['value'],'roi':vp.source_box(a['roi'],q),'reason':a['reason'],'attempts':aa,'normalized_roi_xyxy':a['roi'],'accepted_game_state':None}
    return {'status':'research_candidate_only','source_route':r,'fields':fields,'normalized_model_output':{k:v for k,v in z.items() if k not in ('elapsed_ms','phase_ms')},'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t)/1e6}

def predict(im,declared_viewport=None):return predict_with(im,track.predict,declared_viewport)
def configure():track.configure();return predict
