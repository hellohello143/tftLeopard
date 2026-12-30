"""Research-only source stage track anchor, separately deployed candidate.
Frozen V3.8 exact base unchanged. No model or confidence loosening. Stage
fallback only if base withheld and independently localized progress track.
"""
from __future__ import annotations
import time,math
import numpy as np
from PIL import Image
import native720_exact_speed as base
from lowres_exact_geometry import candidate_boxes_fast
import native_direct_predictor as shared
from predictor import read_stage as fast_stage
F='phase.round_raw'

def segments(row):
    xs=np.flatnonzero(row)
    if not len(xs):return []
    cuts=np.r_[0,np.flatnonzero(np.diff(xs)>3)+1,len(xs)]
    return [(int(xs[l]),int(xs[r-1])+1) for l,r in zip(cuts[:-1],cuts[1:])]

def tracks(im):
    xbase=285;a=np.asarray(im.crop((xbase,0,1020,82)),dtype=np.int16);r,g,b=a.transpose(2,0,1);dark=a.max(2)<=36;cyan=(g>=100)&(b>=100)&(g-r>=32)&(b-r>=32)&(np.abs(g-b)<=45);mask=dark|cyan;H,W=mask.shape;rows=[]
    for y in range(H):
        for l,R in segments(mask[y]):
            n=R-l
            if not 190<=n<=490 or l<5 or R>=W-5:continue
            frac=float(cyan[y,l:R].mean());density=float(mask[y,l:R].mean())
            if density<.94:continue
            rows.append((y,l,R,frac,density))
    groups=[]
    for v in rows:
        y,l,R,frac,d=v;match=next((q for q in groups if y-q[-1][0]<=1 and abs(l-q[-1][1])<=8 and abs(R-q[-1][2])<=8),None)
        if match is None:groups.append([v])
        else:match.append(v)
    out=[]
    for q in groups:
        ys=[p[0] for p in q];ht=max(ys)-min(ys)+1
        if not 2<=ht<=13:continue
        l=round(float(np.median([p[1] for p in q])));R=round(float(np.median([p[2] for p in q])));cy=max(p[3] for p in q);spread=max(p[1] for p in q)-min(p[1] for p in q)+max(p[2] for p in q)-min(p[2] for p in q)
        if spread>20 or cy<.01 and ht<4:continue
        score=float(min(1.,ht/5)*.40+min(1.,cy/.12)*.35+(1-min(1.,spread/20))*.25)
        out.append({'bbox':[l+xbase,min(ys),R+xbase,max(ys)+1],'score':score,'cyan_fraction':cy,'edge_spread':spread})
    out.sort(key=lambda z:(-z['score'],z['bbox']));return out[:3]

def bounds(x,y,w,h):
    return [max(0,round(x-w/2)),max(0,round(y-h/2)),min(1280,round(x+w/2)),min(720,round(y+h/2))]

def stage_context(im,b):
    a=np.asarray(im.crop(b).convert('RGB'),np.float32)/255
    if a.size==0:return False
    # Stage token is light text on dark compact timeline plate. On a
    # random world-body/health rail this dark support is often absent.
    return bool(float(np.mean(a.mean(2)<.28))>=.34 and float(np.quantile(a.mean(2),.95)-np.quantile(a.mean(2),.1))>=.12)

def rail_context(im,t,layout):
    """Require actual timeline plate context, not only a world health bar.
    Expanded rail: dark teal strip plus warm lower trim across the bar.
    Collapsed rail: both teal end plates and visible white stage/timer ink.
    This is independent geometry/color evidence, not a source pixel template.
    """
    x,y,X,Y=t['bbox'];s=max(.72,min(1.35,(X-x)/290))
    if layout=='expanded':
        if y<12:return {'eligible':False,'reason':'expanded_track_has_no_prior_plate'}
        a=np.asarray(im.crop((x,max(0,round(y-24*s)),X,max(1,round(y-5*s)))),np.int16)
        e=np.asarray(im.crop((x,max(0,y-10),X,max(1,y-1))),np.int16)
        r,g,b=a.transpose(2,0,1);teal=(a.mean(2)<77)&(g>=r+3)&(b>=r+3);red,green,blue=e.transpose(2,0,1)
        warmth=(red>=green-3)&(green>=blue-3)&(red-blue>=12)&(e.mean(2)>=28)&(e.mean(2)<=160)
        dark=float((a.mean(2)<75).mean());tf=float(teal.mean());col=float((teal.mean(0)>.45).mean());trim=float(warmth.mean(1).max())
        return {'eligible':dark>=.64 and tf>=.40 and col>=.45 and trim>=.65,'dark_plate_fraction':dark,'teal_fraction':tf,'teal_column_fraction':col,'warm_trim_fraction':trim}
    ends=[]
    for L,R in [(max(0,x-40),max(1,x-2)),(min(1279,X+2),min(1280,X+40))]:
        a=np.asarray(im.crop((L,max(0,y-4),R,min(720,Y+8))),np.int16);r,g,b=a.transpose(2,0,1);teal=(a.mean(2)<77)&(g>=r+3)&(b>=r+3);white=(a.mean(2)>135)&((a.max(2)-a.min(2))<70)
        ends.append({'dark_fraction':float((a.mean(2)<75).mean()),'teal_fraction':float(teal.mean()),'white_glyph_fraction':float(white.mean())})
    ok=all(e['dark_fraction']>=.35 and e['teal_fraction']>=.30 and .02<=e['white_glyph_fraction']<=.35 for e in ends)
    return {'eligible':ok,'end_plates':ends}

def proposals(im,tt):
    allp=[]
    for t in tt:
        if t['score']<.62:continue
        x,y,X,Y=t['bbox'];s=max(.72,min(1.35,(X-x)/290))
        for layout,cx,cy in [('expanded',x+28*s,y-17*s),('collapsed',x-20*s,y+5*s)]:
            if cy<2:continue
            context=rail_context(im,t,layout)
            if not context['eligible']:continue
            search=bounds(cx,cy,62*s,38*s)
            hints=[bounds(cx+dx*s,cy+dy*s,w*s,h*s) for dx,dy,w,h in [(0,0,24,14),(-5,0,24,14),(5,0,24,14),(0,-4,24,14),(0,4,28,16)]]
            if search[2]-search[0]<20 or search[3]-search[1]<8:continue
            for q in candidate_boxes_fast(im,F,hints,search)[:3]:
                b=q['roi'];crop=im.crop(b);e=shared.stage_location_evidence(crop)
                if not e['eligible'] or not stage_context(im,b):continue
                if any(base.overlap(b,z['roi'])>.75 for z in allp):continue
                allp.append({'roi':b,'geometry_score':q['geometry_score'],'track_roi':t['bbox'],'track_score':t['score'],'layout':layout,'location_evidence':e,'rail_context':context})
    return allp[:8]

def fallback(im):
    tt=tracks(im);out=[]
    for q in proposals(im,tt):
        b=q['roi'];crop=im.crop(b);a=shared.pp_fast(crop,F,True);v=a['value'];r=fast_stage(crop) if v is not None else {'value':None};
        if r['value'] is not None and r['value']!=v:v=None
        out.append(q|{'eligible':True,'attempted':True,'readback':{'value':v,'pp_inferences':a['pp_inferences'],'pp':a,'fast':r,'method':'strict_complete_stage_track_context'}})
    return out

def predict(im):
    t=time.perf_counter_ns();z=base.predict(im)
    if z['status']!='research_candidate_only' or z['fields'][F]['value'] is not None:return z
    zz=z['fields'][F];aa=fallback(im);zz['attempts'].extend(aa);w=shared.select(aa)
    if w is not None:zz.update(value=w['readback']['value'],roi=w['roi'],reason='progress_track_localized_complete_stage_token')
    z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return z

def configure():base.configure();return predict
