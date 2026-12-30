"""Exact-compute experiment for 640 route: local grayscale and panel band only.
Same proposal geometry, thresholds, ordering, and arithmetic, no new pixels/labels.
"""
import numpy as np
from PIL import Image
from scipy.ndimage import label,find_objects
from geometry import REGIONS

def panel_candidates_roi_fast(im):
    """Look for dark top rail across lower strip, repeated five-slot vertical dividers.
    Geometry search, no player/state identity, no OCR. Approximate x-origin/scale/y rails
    cover observed development and official staged layouts, not a learned pixel template.
    """
    ybase=287
    if im.size==(640,360):band=im.crop((0,ybase,640,360)).convert('RGB')
    elif im.size==(1280,720):band=im.convert('RGB').resize((640,73),Image.Resampling.BILINEAR,box=(0,574,1280,720))
    else:raise ValueError('unsupported panel dimensions')
    a=np.asarray(band,np.float32)/255
    g=a.mean(-1)
    xd=np.abs(np.diff(a,axis=1,prepend=a[:,:1]));yd=np.abs(np.diff(a,axis=0,prepend=a[:1]));dx=np.maximum(np.maximum(xd[:,:,0],xd[:,:,1]),xd[:,:,2]);dy=np.maximum(np.maximum(yd[:,:,0],yd[:,:,1]),yd[:,:,2])
    H,W=g.shape;out=[]
    from scipy.ndimage import maximum_filter1d
    pairs=np.array([(x0,cw) for x0 in range(75,121,5) for cw in (64,67,70) if x0+66+5*cw<=W-12],dtype=int);xs=pairs[:,0];cws=pairs[:,1];first=xs+66;right=first+5*cws;widths=right-xs;bound=first[:,None]+cws[:,None]*np.arange(6)[None,:]
    for absolute_y in (290,294,298,302):
        y=absolute_y-ybase
        row=y+16;rail=(g[y+2:min(row,y+13)]<.30).mean(0);rp=np.r_[0.,np.cumsum(rail,dtype=np.float64)];tp=np.pad(np.cumsum(dy[max(0,y-2):y+4],axis=1,dtype=np.float64),((0,0),(1,0)));vp=maximum_filter1d(dx[row:min(H,row+43)].mean(0),7,mode='nearest');ep=maximum_filter1d(dx[row:min(H,row+40)].mean(0),7,mode='nearest')
        dark=(rp[right]-rp[xs])/widths;top=((tp[:,right]-tp[:,xs])/widths).max(0);divs=vp[bound];div=divs.mean(1);spread=(divs>.08).mean(1);edge=np.minimum(ep[xs],ep[right]);score=dark*.45+np.minimum(1,top/.15)*.15+np.minimum(1,div/.14)*.22+spread*.1+np.minimum(1,edge/.10)*.08
        for i in np.argsort(-score)[:4]:out.append({'score':float(score[i]),'rail_dark':float(dark[i]),'top_edge':float(top[i]),'divider_mean':float(div[i]),'divider_fraction':float(spread[i]),'outer_edge':float(edge[i]),'panel_origin_xy':[int(xs[i]*2),absolute_y*2],'card_start_x':int(first[i]*2),'card_width':int(cws[i]*2),'panel_right':int(right[i]*2),'row_top':(row+ybase)*2})
    out.sort(key=lambda x:x['score'],reverse=True);return out[:4]


def candidate_boxes_fast(im,field,profile_hints,search_region=None):
    """Generate deterministic local typography proposals within one field band. No OCR values.
    profile_hints = geometry-only reviewed glyph location boxes from dev/staged groups.
    """
    a,b,c,d=REGIONS[field] if search_region is None else search_region;crop=im.crop((a,b,c,d));rgb=np.array(crop.convert('RGB'),np.float32)/255;g=rgb@np.array([.299,.587,.114],np.float32);s=rgb.max(2)-rgb.min(2);H,W=g.shape;lo=float(np.quantile(g,.10));hi=float(np.quantile(g,.97));masks=[g>=max(.40,lo+.52*(hi-lo)),g>=max(.52,lo+.66*(hi-lo)),(g>=max(.38,lo+.48*(hi-lo)))&(s<.35)];boxes=set()
    for mask in masks:
        z,n=label(mask);cs=[]
        for ob in find_objects(z):
            if ob is None:continue
            y,x=ob;ww=x.stop-x.start;hh=y.stop-y.start
            if 2<=ww<=36 and 4<=hh<=23:cs.append((x.start,y.start,x.stop,y.stop))
        cs.sort();cs=cs[:100]
        for i,x in enumerate(cs):
            q=list(x);boxes.add(tuple(q))
            for j in range(i+1,min(i+7,len(cs))):
                z=cs[j];gap=z[0]-q[2];over=max(0,min(q[3],z[3])-max(q[1],z[1]));
                if gap>8:break
                if over<.22*min(q[3]-q[1],z[3]-z[1]):continue
                q=[min(q[0],z[0]),min(q[1],z[1]),max(q[2],z[2]),max(q[3],z[3])]
                if q[2]-q[0]<=65:boxes.add(tuple(q))
    allb=[tuple(b) for b in profile_hints]
    hints_centers=[np.array([(u[0]+u[2])/2,(u[1]+u[3])/2]) for u in profile_hints];scale=np.array([40.,18.])
    for x,y,X,Y in boxes:
        B=(max(a,x+a-1),max(b,y+b-1),min(c,X+a+1),min(d,Y+b+1));allb.append(B)
    bounds=[B for B in allb if 0<=B[0]<B[2]<=1280 and 0<=B[1]<B[3]<=720]
    if not bounds:return []
    x0=min(B[0] for B in bounds);y0=min(B[1] for B in bounds);x1=max(B[2] for B in bounds);y1=max(B[3] for B in bounds)
    gray=np.asarray(im.crop((x0,y0,x1,y1)).convert('L'),np.float32)/255
    def fitness(B):
        x,y,X,Y=B;ww=X-x;hh=Y-y
        if not(0<=x<X<=1280 and 0<=y<Y<=720):return -100.
        if not (6<=hh<=25):return -100.
        if field=='phase.round_raw' and not(13<=ww<=49):return -100.
        if field=='lobby.level' and not(5<=ww<=32):return -100.
        if field=='economy.gold' and not(6<=ww<=66):return -100.
        center=np.array([(x+X)/2,(y+Y)/2]);dist=min(float(np.linalg.norm((center-v)/scale)) for v in hints_centers)
        q=gray[y-y0:Y-y0,x-x0:X-x0];contrast=float(np.quantile(q,.95)-np.quantile(q,.1));shape_pen=abs(hh-14)/17;return contrast-dist*.16-shape_pen*.12
    scores={tuple(z):fitness(tuple(z)) for z in set(tuple(z) for z in allb)};ranked=sorted(scores,key=lambda b:(-scores[b],b));out=[]
    for B in ranked:
        if scores[B]<-.2:continue
        # Separate geometry candidates, suppress near duplicates (center or overlap).
        def iou(A,B):
            q=max(0,min(A[2],B[2])-max(A[0],B[0]))*max(0,min(A[3],B[3])-max(A[1],B[1]));return q/max(1,(A[2]-A[0])*(A[3]-A[1])+(B[2]-B[0])*(B[3]-B[1])-q)
        if any(iou(B,e['roi'])>.6 for e in out):continue
        out.append({'roi':list(B),'geometry_score':scores[B],'source':'generated_component_or_reviewed_geometry_hypothesis'});
        if len(out)>=5:break
    return out
