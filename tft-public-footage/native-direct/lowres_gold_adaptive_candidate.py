"""Separate exact640 gold recovery: source-adaptive coin and complete digit run.
Existing stage-track policy and all admitted values unchanged. No arbitrary
neighbor number fallback. Require unique source coin-relative evidence and
both original-spatial complete digit PP readbacks.
"""
from __future__ import annotations
import time,math
import numpy as np
from scipy.ndimage import label,find_objects
from PIL import Image
import lowres_stage_track_candidate as base
import lowres_source_predictor as v2
import native_direct_predictor as shared
F=base.base.FIELDS[2]

def bright_components(a,threshold):
    m=a.mean(2)>=threshold;z,_=label(m,structure=np.ones((3,3),np.uint8));out=[]
    for j,sl in enumerate(find_objects(z),1):
        if sl is None:continue
        yy,xx=sl;ww=xx.stop-xx.start;hh=yy.stop-yy.start
        if 2<=ww<=11 and 2<=hh<=8 and .65<=ww/hh<=3.0:
            q=z[sl]==j;out.append((sl,q))
    return out

def adaptive_coin_pairs(im,pan):
    ox,oy=pan['panel_origin_xy'];# origin here is actual640 pixels
    left=max(0,ox+193);right=min(640,ox+250);top=max(0,oy-14);bottom=min(360,oy+14)
    if not(0<=left<right<=640 and 0<=top<bottom<=360):return []
    a=np.asarray(im.crop((left,top,right,bottom)).convert('RGB'),np.int16);g=a.mean(2);q5,q90=np.quantile(g,[.12,.92]);
    if q90-q5<18:return []
    # Two source-local contrast hypotheses plus the known broad white
    # threshold. Coin shape and color are evaluated on original pixels.
    thresholds=sorted(set([max(77,float(q5+.44*(q90-q5))),max(95,float(q5+.60*(q90-q5))),105]))
    result=[]
    for thresh in thresholds:
        for sl,m in bright_components(a,thresh):
            yy,xx=sl;h=yy.stop-yy.start;w=xx.stop-xx.start;cx=left+xx.stop;cy=top+round((yy.start+yy.stop)/2)
            if not (200<=((left+(xx.start+xx.stop)/2)-ox)<=242 and -12<=cy-oy<=12 and m.mean()>=.30):continue
            c=a[sl];r,g,b=c.transpose(2,0,1);rb=float((r-b)[m].mean());gb=float((g-b)[m].mean())
            if rb<7 or gb<6:continue
            # Coin shape must be warm compared with its own surrounding dark
            # plate AND distinctly warmer than the following light digits.
            y0=max(0,cy-5);y1=min(360,cy+6);X=min(640,cx+38)
            if X-cx<28:continue
            z=np.asarray(im.crop((cx,y0,X,y1)).convert('RGB'),np.int16);grey=z.mean(2);lo,hi=np.quantile(grey,[.15,.94]);
            if hi-lo<22:continue
            pairs=[]
            for q in [max(83,lo+.48*(hi-lo)),max(98,lo+.61*(hi-lo))]:
                ink=(grey>=q)&((z.max(2)-z.min(2))<68);cols=np.flatnonzero(ink.any(0))
                if not len(cols) or not 1<=cols[0]<=8:continue
                row=[int(cols[0])]
                for k in cols[1:]:
                    if k-row[-1]>3:break
                    row.append(int(k))
                u,U=row[0],row[-1]+1
                if not(1<=U-u<=27 and U+3<ink.shape[1]) or ink[:,U:U+3].any():continue
                ys=np.flatnonzero(ink[:,u:U].any(1))
                if not len(ys) or ys[0]<1 or ys[-1]>=ink.shape[0]-1 or not 3<=ys[-1]-ys[0]+1<=8:continue
                m2=ink[:,u:U];v=z[:,u:U];rr,gg,bb=v.transpose(2,0,1)
                if not m2.any() or rb+gb-float(((rr-bb)+(gg-bb))[m2].mean())<10:continue
                if float(np.mean(v.mean(2)<100))<.25:continue
                pairs.append([max(cx,cx+u-1),max(0,y0+int(ys[0])-1),min(640,cx+U+1),min(360,y0+int(ys[-1])+2)])
            if len(pairs)!=2 or v2.overlap(pairs[0],pairs[1])<.56:continue
            q=[min(pairs[0][0],pairs[1][0]),min(pairs[0][1],pairs[1][1]),max(pairs[0][2],pairs[1][2]),max(pairs[0][3],pairs[1][3])];guard=[max(cx,q[0]-1),max(0,q[1]-1),min(640,q[2]+2),min(360,q[3]+1)]
            coin=[left+xx.start,top+yy.start,cx,top+yy.stop];rec={'roi':q,'guard_roi':guard,'coin_roi':coin,'source_threshold_rois':pairs,'source_coin_chroma':[rb,gb]}
            # Merge repeated photometric component hypotheses only if same
            # independently located coin and same complete token region.
            if any(v2.overlap(q,p['roi'])>.75 and v2.overlap(coin,p['coin_roi'])>.50 for p in result):continue
            result.append(rec)
    return result

def predict(im):
    t=time.perf_counter_ns();z=base.predict(im)
    if z['status']!='research_candidate_only' or not z.get('panel_eligible') or z['fields'][F]['value'] is not None:return z
    gg=z['fields'][F];q=adaptive_coin_pairs(im,z['panel_geometry_source_origin_xy'] and {'panel_origin_xy':z['panel_geometry_source_origin_xy']});prior={a.get('readback',{}).get('value') for a in gg['attempts'] if a.get('readback',{}).get('value') is not None}
    if len(q)==1:
        a=q[0];r=v2.local_views(im,a['roi'],F,a['guard_roi']);value=r['value']
        if prior and prior!={value}:r['value']=None
        gg['attempts'].append(a|{'source':'adaptive_original_coin_and_complete_two_threshold_group','readback':r,'eligible':True,'attempted':True})
        if r['value'] is not None:gg.update(value=r['value'],roi=a['roi'],reason='unique_adaptive_source_coin_and_exact_complete_token')
    z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return z

def configure():base.configure();return predict
