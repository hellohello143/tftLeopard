"""High-raster native-token readback on conservatively routed source viewport.
Original 1280 geometry is a proposal coordinate system only; for larger
complete inner rasters, unavailable tokens can be re-read from the actual
source pixels. Existing frozen policy value unaffected; no arbitrary crop.
"""
from __future__ import annotations
import math,time
import numpy as np
from scipy.ndimage import label,find_objects
from PIL import Image
import native720_viewport_router as vp
import native720_stage_track_fallback as track
import native_direct_predictor as shared
from direct_fast_predictor import overlap
F=shared.FIELDS

def source_box(b,view):return vp.source_box(b,view)
def expand_source(b,view,sx,sy,dx=1,dy=1):
    x,y,X,Y=view;return [max(x,b[0]-math.ceil(sx*dx)),max(y,b[1]-math.ceil(sy*dy)),min(X,b[2]+math.ceil(sx*dx)),min(Y,b[3]+math.ceil(sy*dy))]

def source_support(im,b):
    g=np.asarray(im.crop(b).convert('L'),np.float32)/255
    if min(g.shape)<6:return False
    lo,hi=np.quantile(g,[.1,.95]);contrast=hi-lo
    if contrast<.10:return False
    ink=g>=lo+.65*contrast
    return bool(ink.any() and float(ink[:,:1].mean())<=.55 and float(ink[:,-1:].mean())<=.55)

def pp_pair(im,b,c,f):
    a=shared.pp_fast(im.crop(b),f,False);d=shared.pp_fast(im.crop(c),f,False);val=a['value'] if a['value'] is not None and a['value']==d['value'] else None
    return {'value':val,'source_views':[a,d],'pp_inferences':a['pp_inferences']+d['pp_inferences']}

def source_coin_pairs(im,view,pan):
    vx,vy,VX,VY=view;sx=(VX-vx)/1280;sy=(VY-vy)/720;ox,oy=pan['panel_origin_xy'];search=[max(0,ox+370),max(0,oy-28),min(1280,ox+550),min(720,oy+13)];left,top,right,bottom=source_box(search,view)
    a=np.asarray(im.crop((left,top,right,bottom)).convert('RGB'),dtype=np.int16);r,g,b=a.transpose(2,0,1);warm=(r>=115)&(g>=86)&(r-b>=32)&(g-b>=18)&(r>=g-5)&(r-g<=74);ids,_=label(warm,structure=np.ones((3,3),dtype=np.uint8));out=[]
    for j,sl in enumerate(find_objects(ids),1):
        if sl is None:continue
        yy,xx=sl;cw=(xx.stop-xx.start)/sx;ch=(yy.stop-yy.start)/sy
        if not(5<=cw<=20 and 4<=ch<=14 and .95<=cw/ch<=2.5):continue
        if not .32<=float((ids[sl]==j).mean())<=.98:continue
        cx=left+xx.stop;cy=top+round((yy.start+yy.stop)/2);y0=max(vy,cy-math.ceil(9*sy));y1=min(VY,cy+math.ceil(10*sy));limit=min(VX,cx+math.ceil(76*sx))
        if limit-cx<55*sx:continue
        pixels=np.asarray(im.crop((cx,y0,limit,y1)).convert('RGB'),dtype=np.int16);ink=(pixels.mean(2)>=140)&((pixels.max(2)-pixels.min(2))<60);cols=np.flatnonzero(ink.any(0))
        if not len(cols) or not 2*sx-1<=cols[0]<=13*sx+1:continue
        run=[int(cols[0])]
        for n in cols[1:]:
            if n-run[-1]>math.ceil(5*sx):break
            run.append(int(n))
        u,U=run[0],run[-1]+1
        if U-u<2*sx-1 or U-u>52*sx+1 or U+math.ceil(6*sx)>=ink.shape[1] or ink[:,U:U+math.ceil(5*sx)].any():continue
        ys=np.flatnonzero(ink[:,u:U].any(1))
        if not len(ys) or ys[0]<1 or ys[-1]>=ink.shape[0]-1:continue
        h=(ys[-1]-ys[0]+1)/sy
        if not 6<=h<=16 or float(np.mean(pixels[:,u:U].mean(2)<105))<.34:continue
        q=[max(cx,cx+u-math.ceil(2*sx)),max(vy,y0+int(ys[0])-math.ceil(2*sy)),min(VX,cx+U+math.ceil(2*sx)),min(VY,y0+int(ys[-1])+math.ceil(3*sy))];guard=[max(cx,q[0]-math.ceil(sx)),max(vy,q[1]-math.ceil(sy)),min(VX,q[2]+math.ceil(4*sx)),min(VY,q[3]+math.ceil(sy))]
        if any(overlap(q,z['source_roi_xyxy'])>.65 for z in out):continue
        out.append({'source_roi_xyxy':q,'source_guard_roi_xyxy':guard,'source_coin_roi_xyxy':[left+xx.start,top+yy.start,cx,top+yy.stop]})
    return out

def other_candidates(im,view,f,base_attempts):
    x,y,X,Y=view;sx=(X-x)/1280;sy=(Y-y)/720;out=[]
    for q in base_attempts:
        if not q.get('eligible') or not q.get('attempted'):continue
        if f==F[1]:
            gr=q.get('group')
            if not gr or not gr.get('complete') or gr.get('roi') is None:continue
            b=gr['roi']
        else:
            if not q.get('location_evidence',{}).get('eligible'):continue
            b=q['roi']
        src=source_box(b,view);guard=expand_source(src,view,sx,sy,1,1)
        if any(overlap(src,z['source_roi_xyxy'])>.72 for z in out):continue
        if not source_support(im,src):continue
        read=pp_pair(im,src,guard,f);out.append({'source_roi_xyxy':src,'source_guard_roi_xyxy':guard,'normalized_proposal_roi_xyxy':b,'source_readback':read,'reason':'source_complete_local_token_readback'})
        if len(out)>=3:break
    return out

def select_source(attempts,normalized):
    vv={x['source_readback']['value'] for x in attempts if x['source_readback']['value'] is not None};prev={a.get('readback',{}).get('value') for a in normalized if a.get('eligible') and a.get('readback',{}).get('value') is not None}
    if len(vv)!=1 or (prev and prev!=vv):return None
    return next(q for q in attempts if q['source_readback']['value'] in vv)

def predict(im,declared_viewport=None):
    t=time.perf_counter_ns();z=vp.predict_with(im,track.predict,declared_viewport)
    if z['status']!='research_candidate_only' or z['source_route']['exact_1280_pixels']:return z
    view=z['source_route']['source_viewport_xyxy'];norm=z['normalized_model_output'];im=im.convert('RGB')
    for f,w in z['fields'].items():
        w['source_native_fallback_attempts']=[]
        if w['value'] is not None:continue
        aa=norm['fields'][f]['attempts']
        if f==F[0] or (f==F[1] and norm.get('panel_eligible')):extra=other_candidates(im,view,f,aa)
        elif f==F[2] and norm.get('panel_eligible'):
            pairs=source_coin_pairs(im,view,norm['panel_geometry_evidence']);extra=[]
            if len(pairs)==1:
                p=pairs[0];read=pp_pair(im,p['source_roi_xyxy'],p['source_guard_roi_xyxy'],f);extra=[p|{'source_readback':read,'reason':'source_mandatory_unique_coin_dual_readback'}]
        else:extra=[]
        w['source_native_fallback_attempts']=extra;win=select_source(extra,aa)
        if win is not None:w.update(value=win['source_readback']['value'],roi=win['source_roi_xyxy'],reason=win['reason'])
    z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return z

def configure():track.configure();return predict
