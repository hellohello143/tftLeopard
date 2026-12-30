"""Candidate visual count of small star glyphs in a reviewed detail header.

Research cue, not unit upgrade/star-tier. Requires exact source-local reviewed
panel geometry; arbitrary bright effects or decorative stars can imitate pips.
No count emitted for missing, unsupported, clipped or ambiguous header.
"""
import math
import numpy as np
from PIL import Image,ImageDraw
from scipy.signal import correlate2d
from shop_source_evidence import roi,digest
def star_template(size):
    # Original procedural five-point star, not extracted from game art.
    ss=4;w=size+4;im=Image.new('L',(w*ss,w*ss));d=ImageDraw.Draw(im);cx=(w*ss-1)/2;cy=cx
    outer=size*ss/2;inner=.44*outer
    pts=[(cx+(outer if i%2==0 else inner)*math.cos(-math.pi/2+i*math.pi/5),cy+(outer if i%2==0 else inner)*math.sin(-math.pi/2+i*math.pi/5))for i in range(10)]
    d.polygon(pts,fill=255)
    return np.asarray(im.resize((w,w),Image.Resampling.LANCZOS),dtype=np.float32)/255
def rank_header(gray,scales):
    candidates=[]
    for n in scales:
        star=star_template(n);k=star-star.mean();kn=float(np.linalg.norm(k));w=star.shape[0]
        if min(gray.shape)<w:continue
        sums=correlate2d(gray,np.ones_like(k),mode='valid');sq=correlate2d(gray*gray,np.ones_like(k),mode='valid')
        den=np.sqrt(np.maximum(sq-sums*sums/k.size,0))*kn
        corr=correlate2d(gray,k,mode='valid')/np.maximum(den,1e-6)
        yy,xx=np.where(corr>=.65)
        for y,x in zip(yy,xx):
            patch=gray[y:y+w,x:x+w];contrast=float(patch[star>.65].mean()-patch[star<.1].mean())
            if contrast<.17 or float(patch[star>.65].max())<.45:continue
            candidates.append({'x':float(x+(w-1)/2),'y':float(y+(w-1)/2),'size':n,'correlation':float(corr[y,x])})
    candidates.sort(key=lambda c:-c['correlation']);keep=[]
    for c in candidates:
        if any(math.hypot(c['x']-z['x'],c['y']-z['y'])<max(c['size'],z['size'])*.7 for z in keep):continue
        keep.append(c)
    return keep
def candidate_pips(im,source_sha256,reviewed_panel):
    out={'source_sha256':source_sha256,'candidate_visible_pip_count':None,'verified_count':False,'unit_star_tier':None,'header':None,'status':'unreviewed_panel'}
    if not digest(source_sha256) or not isinstance(reviewed_panel,dict) or reviewed_panel.get('source_sha256')!=source_sha256 or reviewed_panel.get('reviewed_visible_detail_panel') is not True:return out
    b=reviewed_panel.get('panel_outer_xyxy')
    try:panel=roi(im,b)
    except (ValueError,TypeError):return out|{'status':'invalid_panel_bbox'}
    l,t,r,bot=panel['bbox_xyxy_px'];w=r-l;h=bot-t
    if im.size not in ((640,360),(1280,720)) or not (.10<=w/im.width<=.16 and h/w>=1.5):return out|{'status':'unsupported_panel_geometry'}
    center=(l+r)/2;box=[round(center-.18*w),t,round(center+.18*w),round(t+.15*w)]
    try:e=roi(im,box)
    except ValueError:return out|{'status':'clipped_header'}
    a=np.asarray(im.crop(box).convert('RGB'),dtype=np.float32)
    # Neutral/cyan glyph luminance; suppress saturated game effects.
    gray=np.min(a,axis=2)/255
    sizes=(5,7,9,11) if im.width==1280 else (3,5,7)
    hits=rank_header(gray,sizes)
    if not hits:return out|{'header':e,'status':'no_clear_pip_shape'}
    if len(hits)>4:return out|{'header':e,'status':'too_many_shapes'}
    hits.sort(key=lambda x:x['x']);ys=[x['y']for x in hits];xs=[x['x']for x in hits];sizes_seen=[x['size']for x in hits]
    if max(ys)-min(ys)>max(2,min(sizes_seen)*.45):return out|{'header':e,'status':'nonrow_shapes'}
    if len(xs)>1:
        spacing=np.diff(xs);med=float(np.median(sizes_seen))
        if np.min(spacing)<.7*med or np.max(spacing)>2.6*med or np.max(spacing)-np.min(spacing)>.65*med:return out|{'header':e,'status':'irregular_spacing'}
    if abs(np.mean(xs)-(box[2]-box[0]-1)/2)>.09*w:return out|{'header':e,'status':'offcenter_shapes'}
    return out|{'header':e,'status':'unconfirmed_visible_pip_candidate','candidate_visible_pip_count':len(hits),'shape_scores':[round(x['correlation'],6)for x in hits]}
