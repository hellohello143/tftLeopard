"""A separate research candidate for exact 640×360 source rasters.
No upscaled screenshot is claimed to be native 1280. All returned ROIs
are original pixels, all source evidence (panel and coin) computed at 640.
Only local token crops are resized for OCR; no game state is emitted.
"""
from __future__ import annotations
import math,time
import numpy as np
from PIL import Image
from scipy.ndimage import label,find_objects
import native_direct_predictor as shared
import roi_panel_guarded_predictor as base
from compact_pp_worker import configure_dedicated_worker
from geometry import candidate_boxes
from token_groups import complete_group
from direct_fast_predictor import overlap
FIELDS=shared.FIELDS
SCOPE='exact_640x360_source_raster'

def original_box(b):
    return [max(0,b[0]//2),max(0,b[1]//2),min(640,(b[2]+1)//2),min(360,(b[3]+1)//2)]

def enlarged(b,dx,dy):
    x,y,X,Y=b;return [max(0,x-dx),max(0,y-dy),min(640,X+dx),min(360,Y+dy)]

def local_views(im,b,f,alternate=None):
    views=[]
    for q,m in [(b,Image.Resampling.BILINEAR),(alternate or b,Image.Resampling.BICUBIC)]:
        c=im.crop(q).convert('RGB')
        if min(c.size)<3:return {'value':None,'pp_inferences':len(views),'views':views}
        c=c.resize((c.width*2,c.height*2),m);p=shared.pp_fast(c,f,False)
        views.append({'source_roi_xyxy':q,'value':p['value'],'score':p['score']})
        if p['value'] is None:break
    v=views[0]['value'] if len(views)==2 and views[0]['value']==views[1]['value'] else None
    return {'value':v,'pp_inferences':len(views),'views':views}

def source_stage_geometry(im,b):
    g=np.asarray(im.crop(b).convert('L'),np.float32)/255;h,w=g.shape
    if not(6<=w<=25 and 3<=h<=13):return False
    lo,hi=np.quantile(g,[.1,.95]);contrast=hi-lo
    if contrast<.10:return False
    z,n=label(g>=lo+.57*contrast);cnt=0
    for p in find_objects(z):
        if p is None:continue
        yy,xx=p;ww=xx.stop-xx.start;hh=yy.stop-yy.start
        if 1<=ww<=.8*w and 1<=hh<=h:cnt+=1
    return cnt>=2 and .025<=float((z>0).mean())<=.78

def stage_proposals(im,normalized,p):
    f=FIELDS[0];hints=p['glyph_hypotheses'][f];props=candidate_boxes(normalized,f,hints)[:4]
    boxes=[original_box(x['roi']) for x in props]+[original_box(x) for x in hints]
    out=[]
    for q in boxes:
        if q in out or any(overlap(q,z)>.86 for z in out):continue
        if source_stage_geometry(im,q):out.append(q)
    return out[:8]

def coin_proposals(im,pan):
    # Panel origin is normalized by existing geometry function, but all
    # thresholds below refer to the actual source sensor raster.
    ox,oy=[v//2 for v in pan['panel_origin_xy']];left=max(0,ox+185);right=min(640,ox+275);top=max(0,oy-14);bottom=min(360,oy+7)
    sub=np.asarray(im.crop((left,top,right,bottom)),dtype=np.int16);r,g,b=sub.transpose(2,0,1)
    # JPEG chroma subsampling can bleach a tiny warm icon. Segment its
    # actual bright shape first; require local pooled warmth and a chroma
    # differential from the neighbouring white token, not one saturated pixel.
    warm=(sub.mean(2)>=105)
    ids,_=label(warm,structure=np.ones((3,3),dtype=np.uint8));out=[]
    for j,sl in enumerate(find_objects(ids),1):
        if sl is None:continue
        yy,xx=sl;cw=xx.stop-xx.start;ch=yy.stop-yy.start
        if not(2<=cw<=11 and 2<=ch<=8 and .75<=cw/ch<=2.8):continue
        if not .30<=float((ids[sl]==j).mean())<=1.:continue
        mask=(ids[sl]==j);rr,gg,bb=sub[sl].transpose(2,0,1)
        rb=float((rr-bb)[mask].mean());gb=float((gg-bb)[mask].mean())
        if rb<9 or gb<8 or min(float(rr[mask].mean()),float(gg[mask].mean()))<102:continue
        cx=left+xx.stop;cy=top+round((yy.start+yy.stop)/2);y0=max(0,cy-5);y1=min(360,cy+6);X=min(640,cx+38)
        if X-cx<28:continue
        a=np.asarray(im.crop((cx,y0,X,y1)),dtype=np.int16);ink=(a.mean(2)>=116)&((a.max(2)-a.min(2))<58)
        cols=np.flatnonzero(ink.any(0))
        if not len(cols) or not 1<=cols[0]<=7:continue
        run=[int(cols[0])]
        for k in cols[1:]:
            if k-run[-1]>3:break
            run.append(int(k))
        a0,a1=run[0],run[-1]+1
        if not 1<=a1-a0<=26 or a1+3>=ink.shape[1] or ink[:,a1:a1+3].any():continue
        ys=np.flatnonzero(ink[:,a0:a1].any(1))
        if not len(ys) or ys[0]<1 or ys[-1]>=ink.shape[0]-1 or not 3<=ys[-1]-ys[0]+1<=8:continue
        if float(np.mean(a[:,a0:a1].mean(2)<105))<.28:continue
        aa=a[:,a0:a1];m=ink[:,a0:a1];rr,gg,bb=aa.transpose(2,0,1)
        if not np.any(m):continue
        # Pooled coin chroma must be stronger than the adjacent number.
        if rb+gb-float(((rr-bb)+(gg-bb))[m].mean())<12:continue
        q=[max(cx,cx+a0-1),max(0,y0+int(ys[0])-1),min(640,cx+a1+1),min(360,y0+int(ys[-1])+2)]
        guard=[max(cx,q[0]-1),max(0,q[1]-1),min(640,q[2]+2),min(360,q[3]+1)]
        if any(overlap(q,z['roi'])>.65 for z in out):continue
        out.append({'roi':q,'guard_roi':guard,'coin_roi':[left+xx.start,top+yy.start,cx,top+yy.stop]})
    return out

def level_proposals(im,normalized,pan,p):
    f=FIELDS[1];search=shared.region_shift(pan,f);hints=shared.hints_shift(p,pan,f);props=candidate_boxes(normalized,f,hints,search_region=search)[:5]
    out=[]
    for q in props:
        g=complete_group(normalized,q['roi'],search,f)
        if g['roi'] is None or not g['complete']:continue
        b=original_box(g['roi'])
        if any(overlap(b,z)>.72 for z in out):continue
        out.append(b)
    # No unbounded hint or partial token fallback for level.
    return out[:3]

def resolve(attempts):
    values={x['readback']['value'] for x in attempts if x['readback']['value'] is not None}
    return next((x for x in attempts if len(values)==1 and x['readback']['value'] in values),None)

def empty_field():return {'value':None,'roi':None,'attempts':[],'accepted_game_state':None,'reason':'withheld'}

def predict(im):
    t=time.perf_counter_ns();out={f:empty_field() for f in FIELDS}
    if im.size!=(640,360):return {'status':'unsupported_viewport','fields':out,'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t)/1e6}
    im=im.convert('RGB');p,policy=shared.load();pan=base.panel_candidates_roi(im)[0];ok=shared.panel_gate(pan,policy)
    normalized=im.resize((1280,720),Image.Resampling.BILINEAR)
    attempts={f:[] for f in FIELDS}
    for b in stage_proposals(im,normalized,p):
        a=local_views(im,b,FIELDS[0]);attempts[FIELDS[0]].append({'roi':b,'readback':a})
    if ok:
        for b in level_proposals(im,normalized,pan,p):attempts[FIELDS[1]].append({'roi':b,'readback':local_views(im,b,FIELDS[1])})
        coins=coin_proposals(im,pan)
        if len(coins)==1:
            q=coins[0];attempts[FIELDS[2]].append(q|{'readback':local_views(im,q['roi'],FIELDS[2],q['guard_roi'])})
    for f,aa in attempts.items():
        out[f]['attempts']=aa;win=resolve(aa)
        if win is not None:out[f].update(value=win['readback']['value'],roi=win['roi'],reason='source_support_and_complete_spatial_readbacks')
    return {'status':'research_candidate_only','source_profile':SCOPE,'viewport':[0,0,640,360],'fields':out,'panel_eligible':ok,'panel_geometry_source_origin_xy':[v//2 for v in pan['panel_origin_xy']],'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t)/1e6}

def configure():
    """Dedicated worker only. Does not change frozen 1280 code."""
    configure_dedicated_worker();return predict
