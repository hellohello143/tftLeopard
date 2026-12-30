"""V3.3 native-shaped 1280x720 HUD research candidate, source-blind at inference.

Repair readable shop gold that static panel-relative token hypotheses miss:
find a local warm coin-like glyph and a complete, adjacent white character
run. The shop gate remains independent of OCR. Unknowns are not game facts.
"""
from __future__ import annotations
import math,time
import numpy as np
from scipy.ndimage import label,find_objects
import native_direct_predictor as shared
import direct_fast_predictor as fast

def coin_token_pairs(im,pan):
    # Broad source-profile scale, deliberately independent of underlying
    # balance value, number of digits, or saved per-frame position.
    ox,oy=pan['panel_origin_xy'];left=max(0,ox+370);right=min(im.width,ox+550);top=max(0,oy-28);bottom=min(im.height,oy+13)
    if right<=left or bottom<=top:return []
    sub=np.asarray(im.crop((left,top,right,bottom)).convert('RGB'),dtype=np.int16)
    r,g,b=sub.transpose(2,0,1)
    warm=(r>=115)&(g>=86)&(r-b>=32)&(g-b>=18)&(r>=g-5)&(r-g<=74)
    ids,_=label(warm,structure=np.ones((3,3),dtype=np.uint8))
    result=[]
    for j,sl in enumerate(find_objects(ids),1):
        if sl is None:continue
        yy,xx=sl;cw=xx.stop-xx.start;ch=yy.stop-yy.start
        if not (5<=cw<=20 and 4<=ch<=14 and .95<=cw/ch<=2.5):continue
        fraction=float((ids[sl]==j).mean())
        if not .32<=fraction<=.98:continue
        cx=left+xx.stop;cy=top+round((yy.start+yy.stop)/2)
        y0=max(0,cy-9);y1=min(im.height,cy+10);limit=min(im.width,cx+76)
        if limit-cx<55:continue
        pixels=np.asarray(im.crop((cx,y0,limit,y1)).convert('RGB'),dtype=np.int16)
        # White HUD digits on a dark plate; use brightness as well as low
        # chroma so the adjacent streak medallion is not token evidence.
        ink=(pixels.mean(2)>=140)&((pixels.max(2)-pixels.min(2))<60)
        columns=np.flatnonzero(ink.any(0))
        if not len(columns) or not 2<=columns[0]<=13:continue
        run=[int(columns[0])]
        for n in columns[1:]:
            if n-run[-1]>5:break
            run.append(int(n))
        a,X=run[0],run[-1]+1
        # Require trailing clear space. More glyphs out of bounds, or a
        # component touching row boundaries, represents an incomplete token.
        if X-a<2 or X-a>52 or X+6>=ink.shape[1] or ink[:,X:X+5].any():continue
        ys=np.flatnonzero(ink[:,a:X].any(1))
        if not len(ys) or ys[0]<1 or ys[-1]>=ink.shape[0]-1:continue
        h=int(ys[-1]-ys[0]+1)
        if not 6<=h<=16:continue
        if float(np.mean(pixels[:,a:X].mean(2)<105))<.34:continue
        b0=max(0,cx+a-2);b1=max(0,y0+int(ys[0])-2);b2=min(im.width,cx+X+2);b3=min(im.height,y0+int(ys[-1])+3)
        tight=[b0,b1,b2,b3];guard=[max(cx,b0-1),max(0,b1-1),min(im.width,b2+4),min(im.height,b3+1)]
        if any(fast.overlap(tight,q['roi'])>.65 for q in result):continue
        result.append(dict(roi=tight,guard_roi=guard,coin_roi=[left+xx.start,top+yy.start,cx,top+yy.stop]))
    return result

def predict(image, diagnostic_all_fields=False):
    st=time.perf_counter_ns();out=fast.predict(image,diagnostic_all_fields)
    if out['status']!='research_candidate_only' or not out['panel_eligible']:return out
    f='economy.gold';z=out['fields'][f]
    if z['value'] is not None:return out
    pairs=coin_token_pairs(image,out['panel_geometry_evidence'])
    if len(pairs)==1:
        q=pairs[0];a=shared.pp_fast(image.crop(q['roi']),f,False);g=shared.pp_fast(image.crop(q['guard_roi']),f,False)
        val=a['value'] if a['value'] is not None and a['value']==g['value'] else None
        # A clipped long value must not turn into a shorter known value, and
        # a widened candidate alone cannot be accepted.
        z['attempts'].append(dict(**q,eligible=True,attempted=True,geometry_score=0.,readback={'value':val,'pp_inferences':2},method='anchored_dual_spatial_gold'))
        if val is not None:z.update(value=val,roi=q['roi'],reason='coin_anchor_complete_spatial_consensus')
    out['elapsed_ms']=(time.perf_counter_ns()-st)/1e6
    return out
