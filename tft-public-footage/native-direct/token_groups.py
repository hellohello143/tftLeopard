"""Component-complete native numeric text group isolation. No source image fitting or numeric labels."""
import numpy as np
from scipy.ndimage import label,find_objects

def complete_group(image,seed,search,field):
    """Merge same-baseline nearby plausible light text components, preserving small comma
    inside group. Exclude saturated icon components, detect unresolved adjacent ink/clipping.
    Return tight bbox candidate + conservative complete geometry evidence (not text correctness).
    """
    sa,sb,sc,sd=search;a,b,c,d=seed;h=d-b;cx=(a+c)/2;cy=(b+d)/2
    # Larger horizontal neighborhood around seed, no blind clipping at a former 3-digit width.
    x0=max(sa,round(cx-(44 if field=='economy.gold' else 24)));x1=min(sc,round(cx+(44 if field=='economy.gold' else 24)));y0=max(sb,b-5);y1=min(sd,d+5)
    if x1<=x0 or y1<=y0:return {'roi':None,'complete':False,'reason':'degenerate_search','component_count':0}
    rgb=np.array(image.crop((x0,y0,x1,y1)).convert('RGB'),np.float32)/255;g=rgb@np.array([.299,.587,.114],np.float32);sat=rgb.max(2)-rgb.min(2);lo=float(np.quantile(g,.12));hi=float(np.quantile(g,.96));
    if hi-lo<.12:return {'roi':None,'complete':False,'reason':'flat_token_region','component_count':0}
    # Pale high-contrast glyphs; fallback bright mask when no candidates, but color saturation still measured.
    masks=[(g>=max(.38,lo+.52*(hi-lo)))&(sat<.40),g>=max(.43,lo+.60*(hi-lo))];allsets=[]
    for mask in masks:
        lab,n=label(mask);comps=[]
        for z in find_objects(lab):
            if z is None:continue
            yy,xx=z;ww=xx.stop-xx.start;hh=yy.stop-yy.start
            if ww<1 or hh<2 or ww>30 or hh>max(25,h*1.5):continue
            sat_mean=float(sat[yy,xx].mean());cx0=(xx.start+xx.stop)/2+x0;cy0=(yy.start+yy.stop)/2+y0;B=(xx.start+x0,yy.start+y0,xx.stop+x0,yy.stop+y0)
            # Keep digit-height components and smaller punctuation at the baseline. Saturated broad icon excluded.
            digit=hh>=max(4,.32*h) and sat_mean<.55;punct=2<=hh<max(4,.32*h) and ww<=5 and abs(cy0-(d-3))<=7
            if digit or punct:comps.append((B,digit,sat_mean))
        allsets.append(comps)
    for comps in allsets:
        seed_hits=[i for i,(B,digit,_) in enumerate(comps) if digit and max(0,min(B[2],c)-max(B[0],a))*max(0,min(B[3],d)-max(B[1],b))>0]
        if not seed_hits:continue
        keep=set(seed_hits);changed=True
        while changed:
            changed=False;group=[comps[i][0] for i in keep];A=min(z[0] for z in group);B=min(z[1] for z in group);C=max(z[2] for z in group);D=max(z[3] for z in group)
            for i,(q,digit,satmean) in enumerate(comps):
                if i in keep:continue
                gap=max(0,max(A,q[0])-min(C,q[2]));over=max(0,min(D,q[3])-max(B,q[1]));small=not digit;aligned=over>=max(2,.25*min(D-B,q[3]-q[1])) or (small and abs(q[3]-D)<=7)
                if aligned and gap<=max(3,round((D-B)*.28)) and max(C,q[2])-min(A,q[0])<=(72 if field=='economy.gold' else 40):keep.add(i);changed=True
        group=[comps[i][0] for i in keep];digit_count=sum(comps[i][1] for i in keep);A=min(z[0] for z in group);B=min(z[1] for z in group);C=max(z[2] for z in group);D=max(z[3] for z in group)
        if digit_count<1 or C-A<3 or D-B<5:continue
        # Reject unresolved neighboring same-baseline digit components close enough to imply clipped token.
        unresolved=False
        for i,(q,digit,satmean) in enumerate(comps):
            if i in keep or not digit:continue
            gap=max(0,max(A,q[0])-min(C,q[2]));over=max(0,min(D,q[3])-max(B,q[1]));
            if 0<=gap<=max(5,.38*(D-B)) and over>=.45*min(D-B,q[3]-q[1]):unresolved=True
        box=[max(sa,A-1),max(sb,B-2),min(sc,C+1),min(sd,D+2)];at_boundary=A<=x0+1 or C>=x1-1;complete=not unresolved and not at_boundary and 3<=C-A<=(70 if field=='economy.gold' else 38)
        return {'roi':box,'complete':bool(complete),'reason':'component_group_has_clear_horizontal_boundaries' if complete else 'possible_clipped_or_neighboring_glyph','component_count':int(digit_count),'punctuation_components':len(keep)-int(digit_count),'contrast':hi-lo,'search_bounds':[x0,y0,x1,y1]}
    return {'roi':None,'complete':False,'reason':'no_aligned_numeric_components','component_count':0}
