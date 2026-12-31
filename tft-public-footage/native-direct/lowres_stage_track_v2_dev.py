"""Native640 physical stage rail + complete source glyph-pair evidence.
Separate frozen V3.2 base remains unchanged. Fallback only where prior
stage unknown. Original-pixel rail, crop and separator, no synthetic model.
"""
from __future__ import annotations
import math,re,time
import numpy as np
from PIL import Image,ImageOps
from scipy.ndimage import label,find_objects
import lowres_source_v32_exact as base
import lowres_source_predictor as v2
from lowres_exact_geometry import candidate_boxes_fast
from predictor import read_stage as fast_stage
import predictor_v2 as pp
F=base.FIELDS[0]

def runs(mask,gap=3):
    a=np.flatnonzero(mask)
    if not len(a):return []
    cuts=np.r_[0,np.flatnonzero(np.diff(a)>gap)+1,len(a)]
    return [(int(a[x]),int(a[y-1])+1) for x,y in zip(cuts[:-1],cuts[1:])]

def tracks(im):
    xbase=142;a=np.asarray(im.crop((xbase,0,510,48)),dtype=np.int16);r,g,b=a.transpose(2,0,1);dark=(a.mean(2)<=43)&(a.max(2)<=65);cyan=(g>=70)&(b>=70)&(g-r>=18)&(b-r>=18)&(np.abs(g-b)<=65);mask=dark|cyan;rows=[];H,W=mask.shape
    for y in range(H):
        for l,R in runs(mask[y],4):
            if not (90<=R-l<=250 and l>=3 and R<W-3):continue
            if float(mask[y,l:R].mean())<.87:continue
            cy=float(cyan[y,l:R].mean());rows.append((y,l,R,cy))
    groups=[]
    for v in rows:
        y,l,R,cy=v;q=next((p for p in groups if y-p[-1][0]<=1 and abs(l-p[-1][1])<=7 and abs(R-p[-1][2])<=7),None)
        if q is None:groups.append([v])
        else:q.append(v)
    out=[]
    for q in groups:
        ys=[r[0] for r in q];h=max(ys)-min(ys)+1
        if not 1<=h<=7:continue
        l=round(float(np.median([r[1] for r in q])));R=round(float(np.median([r[2] for r in q])));cy=max(r[3] for r in q);spread=max(r[1] for r in q)-min(r[1] for r in q)+max(r[2] for r in q)-min(r[2] for r in q)
        if spread>16 or cy<.01 and h<2:continue
        score=float(min(1.,h/3)*.40+min(1.,cy/.12)*.35+(1-min(1.,spread/16))*.25);out.append({'bbox':[l+xbase,min(ys),R+xbase,max(ys)+1],'score':score,'cyan_fraction':cy,'edge_spread':spread})
    return sorted(out,key=lambda r:(-r['score'],r['bbox']))[:10]

def rail_context(im,t,layout):
    x,y,X,Y=t['bbox'];s=max(.72,min(1.35,(X-x)/145))
    if layout=='expanded':
        if y<6:return {'eligible':False,'reason':'no_expanded_prior_plate'}
        a=np.asarray(im.crop((x,max(0,round(y-12*s)),X,max(1,round(y-2.5*s)))),np.int16);e=np.asarray(im.crop((x,max(0,y-6),X,max(1,y-1))),np.int16);r,g,b=a.transpose(2,0,1);teal=(a.mean(2)<86)&(g>=r+2)&(b>=r+2);red,green,blue=e.transpose(2,0,1);warm=(red>=green-5)&(green>=blue-5)&(red-blue>=8)&(e.mean(2)>=25)&(e.mean(2)<=170)
        dark=float((a.mean(2)<85).mean());tf=float(teal.mean());col=float((teal.mean(0)>.42).mean());trim=float(warm.mean(1).max())
        return {'eligible':dark>=.64 and tf>=.28 and col>=.4 and trim>=.18,'dark_plate_fraction':dark,'teal_fraction':tf,'teal_column_fraction':col,'warm_trim_fraction':trim}
    ends=[]
    for L,R in [(max(0,x-20),max(1,x-1)),(min(639,X+1),min(640,X+20))]:
        a=np.asarray(im.crop((L,max(0,y-2),R,min(360,Y+4))),np.int16);r,g,b=a.transpose(2,0,1);teal=(a.mean(2)<86)&(g>=r+2)&(b>=r+2);white=(a.mean(2)>112)&((a.max(2)-a.min(2))<70);ends.append({'dark_fraction':float((a.mean(2)<85).mean()),'teal_fraction':float(teal.mean()),'white_glyph_fraction':float(white.mean())})
    return {'eligible':all(e['dark_fraction']>=.30 and e['teal_fraction']>=.28 and .01<=e['white_glyph_fraction']<=.50 for e in ends),'end_plates':ends}

def bounds(cx,cy,w,h):return [max(0,round(cx-w/2)),max(0,round(cy-h/2)),min(640,round(cx+w/2)),min(360,round(cy+h/2))]

def dash_evidence(crop):
    a=np.asarray(crop.convert('L'),np.float32)/255;h,w=a.shape
    if not(8<=w<=25 and 5<=h<=14):return False
    lo,hi=np.quantile(a,[.1,.95]);
    if hi-lo<.18:return False
    centers=[]
    for frac in (.48,.60):
        m=a>=lo+frac*(hi-lo);spans=[]
        for x in range(w):
            yy=np.flatnonzero(m[:,x]);spans.append((len(yy),int(yy[-1]-yy[0]+1) if len(yy) else 0,float(yy.mean()) if len(yy) else 0))
        zz=[]
        for x in range(max(2,round(w*.30)),min(w-2,round(w*.70)+1)):
            n,hh,cy=spans[x]
            if not(1<=hh<=2 and .22*h<=cy<=.82*h):continue
            l=m[:,:x];r=m[:,x+1:];ly=np.flatnonzero(l.any(1));ry=np.flatnonzero(r.any(1))
            if not(len(ly)>=3 and len(ry)>=3 and l.sum()>=4 and r.sum()>=4):continue
            if spans[x-1][1]!=0 and spans[x+1][1]!=0:continue
            if max(z[1] for z in spans[:x])<3 or max(z[1] for z in spans[x+1:])<3:continue
            zz.append(x)
        centers.append(zz)
    return bool(centers[0] and centers[1] and any(abs(x-y)<=1 for x in centers[0] for y in centers[1]))

def complete_support(im,b):
    a=np.asarray(im.crop(b).convert('L'),np.float32)/255;h,w=a.shape
    if not v2.source_stage_geometry(im,b) or not(8<=w<=25 and 4<=h<=14):return False
    lo,hi=np.quantile(a,[.1,.95]);m=a>=lo+.65*(hi-lo)
    if not m.any():return False
    # A cropped source edge with bright stroke touching the edge cannot
    # authorize fallback recognition of missing digit geometry.
    if b[1]==0 and m[0].any():return False
    if float(m[:,0].mean())>.45 or float(m[:,-1].mean())>.45:return False
    return True

def proposals(im):
    norm=im.resize((1280,720),Image.Resampling.BILINEAR);out=[]
    for t in tracks(im):
        if t['score']<.43:continue
        x,y,X,Y=t['bbox'];s=max(.72,min(1.35,(X-x)/145))
        for layout,cx,cy in [('expanded',x+14*s,y-8.5*s),('collapsed',x-10*s,y+2.5*s)]:
            ct=rail_context(im,t,layout)
            if not ct['eligible'] or cy<1.5:continue
            # The short track segment may begin after a JPEG-dimmed/cursor
            # occluded left half. Additional source-left hypothesis is only
            # accepted if the same real rail context and full token agree.
            centers=[(cx,cy)]+([(x-20*s,cy)] if layout=='expanded' and X-x<125 else [])
            for cx0,cy0 in centers:
                search=bounds(cx0,cy0,33*s,22*s);hints=[bounds(cx0+dx*s,cy0+dy*s,w*s,h*s) for dx,dy,w,h in [(0,0,12,7),(-2,0,13,8),(2,0,13,8),(0,-1,14,8),(0,1,14,9)]]
                p2=[2*q for q in search];hs=[[2*q for q in b] for b in hints]
                if search[2]-search[0]<10 or search[3]-search[1]<4:continue
                found=candidate_boxes_fast(norm,F,hs,p2)[:4];boxes=[v2.original_box(z['roi']) for z in found]+hints
                for b in boxes:
                    if any(v2.overlap(b,z['roi'])>.88 for z in out):continue
                    if not complete_support(im,b):continue
                    if not dash_evidence(im.crop(b)):continue
                    out.append({'roi':b,'source_track_roi':t['bbox'],'rail_context':ct,'layout':layout})
                    if len(out)>=12:return out
    return out

def raw_pp(crop,normalize=False):
    c=crop.convert('L');c=ImageOps.autocontrast(c,cutoff=5) if normalize else c;c=c.resize((c.width*3,c.height*3),Image.Resampling.BICUBIC);s,p=pp.pp_reader().read(c);m=re.fullmatch(r'([1-9])([-\.]?)([1-9])',s.strip());return {'pair':m.group(1)+'-'+m.group(3) if m else None,'literal_dash':bool(m and m.group(2)=='-'),'score':p}

def read(im,b):
    c=im.crop(b);q=v2.enlarged(b,1,1);d=im.crop(q);a=raw_pp(c);z=raw_pp(d,True);vals=[a,z];strong={v['pair'] for v in vals if v['pair'] is not None and v['score']>=.85};literal={v['pair'] for v in vals if v['literal_dash'] and v['score']>=.90};
    fast=[fast_stage(c.resize((c.width*2,c.height*2),m)).get('value') for m in (Image.Resampling.BILINEAR,Image.Resampling.NEAREST)];ff={r for r in fast if r is not None};v=None
    if len(strong)==1 and not (ff and ff!=strong):
        k=next(iter(strong));
        # Usual route is two exact literal stage tokens on distinct full
        # spatial crops. A punctuation-degraded tiny OCR result is permitted
        # only with explicit source dash, both independent fast-sequence
        # agreements, and at least one full exact two-digit PP pair >= .90.
        strict=all(x['pair']==k and x['literal_dash'] and x['score']>=.90 for x in vals)
        guarded=all(x==k for x in fast) and any(x['pair']==k and x['score']>=.90 for x in vals)
        if strict or guarded:v=k
    return {'value':v,'source_guard_roi':q,'pp_views':vals,'fast_views':fast,'pp_inferences':2,'reason':'rail_context_separator_and_complete_pair'}

def predict(im):
    t=time.perf_counter_ns();z=base.predict(im)
    if z['status']!='research_candidate_only' or z['fields'][F]['value'] is not None:return z
    f=z['fields'][F];original=list(f['attempts']);prior={q['readback']['value'] for q in original if q.get('readback',{}).get('value') is not None}
    aa=[q|{'readback':read(im,q['roi']),'attempted':True,'eligible':True} for q in proposals(im)]
    # Fixed-layout source geometry was already validated by V3.2.
    # For a previously proposed crop, the native dash must be physically
    # present and both independent fast sequence readbacks must support the
    # same exact two-digit PP pair, not merely additional PP interpolation.
    for q in original:
        b=q['roi']
        if any(v2.overlap(b,a['roi'])>.92 for a in aa):continue
        if not complete_support(im,b) or not dash_evidence(im.crop(b)):continue
        r=read(im,b);v=r['value']
        if v is None or not all(x==v for x in r['fast_views']):r['value']=None
        aa.append({'roi':b,'source':'fixed_layout_complete_pair_independent_fast_guard','readback':r,'attempted':True,'eligible':True})
    f['attempts'].extend(aa);vals={q['readback']['value'] for q in aa if q['readback']['value'] is not None}
    if len(vals)==1 and (not prior or prior==vals):
        win=next(q for q in aa if q['readback']['value'] in vals);f.update(value=win['readback']['value'],roi=win['roi'],reason='original640_timeline_complete_stage_pair')
    z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6;return z

def configure():base.configure();return predict
