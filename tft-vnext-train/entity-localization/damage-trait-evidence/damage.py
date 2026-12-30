"""Find color-bar rows in the right side damage panel. No portrait identity association."""
from PIL import Image,ImageOps
import numpy as np
from scipy import ndimage as nd
def locate(im):
    w,h=im.size
    if w<480 or abs(w/h-16/9)>.05:return []
    a=np.asarray(im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)).astype(np.float32)
    r,g,b=a.transpose(2,0,1)
    # Damage bars permit red/orange, blue or muted pale segments with dark backing.
    mask=((r-g>24)&(r-b>18)&(r>70))|((b-r>18)&(b-g>9)&(b>90))|((b-r>22)&(g-r>12)&(b>65))
    roi=mask[65:304,574:636];z=nd.binary_closing(roi,structure=np.ones((1,3)));lab,n=nd.label(z,structure=np.ones((3,3),bool));cand=[]
    for sl in nd.find_objects(lab):
        if not sl:continue
        y,x=sl;bw=x.stop-x.start;bh=y.stop-y.start
        if not (5<=bw<=62 and 1<=bh<=6 and bw/bh>=2.0):continue
        l=x.start+574;t=y.start+65;rr=x.stop+574;bb=y.stop+65
        if not 577<=l<=606:continue
        # A true bar ends below a narrow white numeric text band.
        crop=a[max(0,t-9):max(0,t-1),max(0,l-2):636]
        mx=crop.max(2);mi=crop.min(2);text=(mi>85)&(mx-mi<85)
        if not .02<text.mean()<.62:continue
        cand.append((l,t,rr,bb))
    # Group nearby segments in each row, then demand repetition at common left edge & regular row spacing.
    groups=[]
    for l,t,r,b in sorted(cand,key=lambda q:q[1]):
        if groups and abs(t-groups[-1][1])<=2:
            v=groups[-1];groups[-1]=[min(v[0],l),min(v[1],t),max(v[2],r),max(v[3],b)]
        else:groups.append([l,t,r,b])
    best=[]
    for seed in groups:
        subset=[z for z in groups if abs(z[0]-seed[0])<=6];sub=sorted(subset,key=lambda z:z[1])
        if len(subset)>len(best):best=sub
    if len(best)<2:return []
    edges=[z[1] for z in best];steps=np.diff(edges);g=float(np.median(steps))
    if not 15<=g<=29:return []
    best=[z for z in best if any(14<=abs(z[1]-u[1])<=31 for u in best if u is not z)]
    def s(bb):return [round(v*(w/640 if i%2==0 else h/360)) for i,v in enumerate(bb)]
    return [dict(row_index=i,row_bbox_xyxy=s([max(0,l-34),max(0,t-13),637,min(360,b+3)]),number_bbox_candidate=s([l-1,max(0,t-12),min(637,l+43),max(0,t-1)]),bar_color_bbox=s([l,t,r,b]),portrait_bbox_candidate=s([l-32,t-14,l-9,t+8]),canonical_unit_id=None,numeric_damage=None,owner=None) for i,(l,t,r,b) in enumerate(best)]
def read_number(im,bb,reader):
    import re
    crop=im.crop(tuple(bb));raw=reader.read(crop);contr=reader.read(ImageOps.autocontrast(ImageOps.grayscale(crop)).convert('RGB'))
    def valid(q):return q[1]>=.89 and bool(re.fullmatch(r'(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,7})',q[0].strip()))
    if valid(raw) and valid(contr) and raw[0].replace(',','').strip()==contr[0].replace(',','').strip():return int(raw[0].replace(',','').strip())
    return None
