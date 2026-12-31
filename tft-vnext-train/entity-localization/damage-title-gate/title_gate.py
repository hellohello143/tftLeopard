"""Independent exact literal title gate, no forced row geometry fallback."""
import hashlib,io,re,sys,unicodedata
from pathlib import Path
from PIL import Image,ImageOps
import numpy as np
from scipy import ndimage as nd
P=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(P/'damage-row-repeat'));from repeat_rows import locate
def norm(s):return unicodedata.normalize('NFC',' '.join(s.strip().split())).casefold()
def proposals(im,viewport):
    w,h=im.size
    if viewport is None or len(viewport)!=4 or any(not isinstance(x,int) for x in viewport):return []
    l,t,r,b=viewport;vw=r-l;vh=b-t
    if not (0<=l<r<=w and 0<=t<b<=h and vw%640==0 and vh%360==0 and vw//640==vh//360 and 1<=vw//640<=4):return []
    s=vw/1280
    # Use only the fixed title band above first row: no row model used to find text.
    left,top,right,bottom=1142,145,1279,216
    crop=im.crop(viewport).convert('RGB').resize((1280,720),Image.Resampling.BILINEAR).crop((left,top,right,bottom))
    a=np.asarray(crop).astype(np.float32);lum=a.mean(2);bg=nd.minimum_filter(lum,size=(7,7));rel=lum-bg
    ink=(rel>14)&(lum>45)&((a.max(2)-a.min(2)<100)|(lum>110));p=ink.mean(1);on=p>.035
    v=np.diff(np.r_[False,on,False].astype(np.int8));runs=[]
    for y,z in zip(np.flatnonzero(v==1),np.flatnonzero(v==-1)):
        if not 3<=z-y<=20:continue
        col=ink[y:z].any(0);xx=np.flatnonzero(col)
        if len(xx)<8:continue
        # Title band fixed to left of pane; include exact visible span, no inferred text.
        q=[left+max(0,int(xx.min())-3),top+max(0,int(y)-3),left+min(crop.width,int(xx.max())+4),top+min(crop.height,int(z)+3)]
        runs.append((float(p[y:z].sum()),q))
    # Rank compact line stroke support; cap prevents expensive whole-pane guessing.
    rows=[]
    for _,bb in sorted(runs,key=lambda v:-v[0])[:4]:
        q=[round(l+bb[0]*s),round(t+bb[1]*s),round(l+bb[2]*s),round(t+bb[3]*s)]
        if q[2]>q[0] and q[3]>q[1]:rows.append(q)
    return rows
def exact_title(im,viewport,reader,accepted_literals=('Damage Dealt',)):
    if reader is None:return dict(title_candidate=None,bbox=None,checked=0,reason='reader_not_available')
    allowed={norm(x) for x in accepted_literals if isinstance(x,str) and norm(x)}
    bb=proposals(im,viewport)
    matches=[]
    for b in bb:
        c=im.crop(b).convert('RGB')
        # Keep native source crop, independent preprocessing views required.
        aa=reader.read(c);v=ImageOps.autocontrast(ImageOps.grayscale(c)).convert('RGB');zz=reader.read(v)
        if min(aa[1],zz[1])>=.88 and norm(aa[0])==norm(zz[0]) and norm(aa[0]) in allowed:matches.append((aa[0].strip(),b))
    if len({norm(x[0]) for x in matches})!=1:return dict(title_candidate=None,bbox=None,checked=len(bb),reason='no_unique_exact_damage_title')
    return dict(title_candidate=matches[0][0],bbox=matches[0][1],checked=len(bb),reason='unverified_exact_literal_corroboration')
def run(data,viewport,reader=None,accepted_literals=('Damage Dealt',)):
    d=hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as im:
        w,h=im.size;t=exact_title(im,viewport,reader,accepted_literals);result=dict(source_sha256=d,frame_size=[w,h],source_viewport=viewport,title_evidence=t,damage_pane_candidate=False,scene_verified=False,row_candidates=[],canonical_state=None,state_write=False)
        # Absolutely no generic shape fallback when exact title is not corroborated.
        if t['title_candidate'] is not None:
            result['damage_pane_candidate']=True;result['row_candidates']=locate(im,scene='damage_panel_visible',viewport=viewport)
        return result
