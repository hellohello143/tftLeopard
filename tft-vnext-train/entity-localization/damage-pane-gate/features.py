"""Damage pane structural signature in normalized 1280 source space, no text identity."""
import numpy as np
from PIL import Image
def features(im,rows,viewport):
    if len(rows)<3:return None
    a=np.asarray(im.crop(viewport).convert('RGB').resize((1280,720),Image.Resampling.BILINEAR)).astype(np.float32)
    l,t,r,b=viewport;s=(r-l)/1280
    box=lambda bb:[round((bb[0]-l)/s),round((bb[1]-t)/s),round((bb[2]-l)/s),round((bb[3]-t)/s)]
    p=[box(q['portrait_bbox_candidate']) for q in rows];p.sort(key=lambda z:z[1]);x=int(np.median([z[0] for z in p]));top=p[0][1];bot=p[-1][3]
    # Damage pane has a vertically coherent matte background at its left gutter.
    y0=max(80,top-58);y1=min(640,bot+9)
    best=None
    for left in range(max(1120,x-36),max(1121,x-5),2):
        g=a[y0:y1,left:left+5]
        if g.size==0:continue
        lum=g.mean(2);med=np.median(g,axis=(0,1))
        dark=float((lum<62).mean());stable=float((np.max(np.abs(g-med),axis=2)<17).mean());dy=np.abs(np.diff(lum,axis=0)).mean()
        # A panel margin is dark, style-stable and continuous; dim leaderboard clutter less stable.
        score=dark*stable-max(0,float(dy)-3)/45
        if best is None or score>best[0]:best=(score,left,dark,stable,float(dy),med.tolist())
    if best is None:return None
    score,left,dark,stable,dy,med=best
    # Title area is above row sequence; brightish compact text over matte dark background.
    title=[max(0,left+4),max(0,top-72),min(1280,left+122),max(0,top-17)]
    hp=a[title[1]:title[3],title[0]:title[2]]
    if hp.size==0:return None
    hl=hp.mean(2);hmed=np.median(hl);grad=np.abs(np.diff(hl,axis=1,prepend=hl[:,:1]))+np.abs(np.diff(hl,axis=0,prepend=hl[:1]))
    ink=(hl>hmed+13)&(grad>7);ym=ink.mean(1);active=ym>.04;d=np.diff(np.r_[False,active,False].astype(np.int8));bands=[(u,v) for u,v in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)) if 2<=v-u<=20]
    matte=float((hl<hmed+25).mean());return dict(gutter_score=round(float(score),4),gutter_dark=round(dark,4),gutter_stable=round(stable,4),gutter_vertical_change=round(dy,3),title_matte=round(matte,4),title_line_opportunities=len(bands),normalized_title_box=title,normalized_line_boxes=[[title[0],title[1]+max(0,u-2),title[2],title[1]+min(len(hl),v+2)] for u,v in bands])
