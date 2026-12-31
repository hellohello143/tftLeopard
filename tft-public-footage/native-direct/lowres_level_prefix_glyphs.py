"""Independent finite-prefix shape prototype; deliberately not a general OCR.
Synthetic fonts only; not promoted to actual source admissions without tests.
"""
from __future__ import annotations
import functools
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
LATIN=tuple('/usr/share/fonts/truetype/dejavu/'+x for x in ('DejaVuSans.ttf','DejaVuSans-Bold.ttf','DejaVuSansCondensed.ttf','DejaVuSerif.ttf'))
CJK=tuple('/usr/share/fonts/opentype/noto/'+x for x in ('NotoSansCJK-Regular.ttc','NotoSansCJK-Bold.ttc'))
POSITIVE=('Lvl','LvL','LVL','Lvl.','Lv.','Level','Nivel','Nível','Niv.','Stufe','Livello','Seviye','等級','等级','レベル','레벨','Уровень')
NEGATIVE=('XP','Rank','Time','Gold','Shop','HP','Buy','Sell','Team','Buff','Score','Stage','Damage','Wins','Loss','经验','經驗','金幣','金币','排名','生命','商店','ゴールド','体力','経験','ショップ','ランク','골드','체력','경험치','상점','순위','Золото','Опыт','Ранг','Магазин')
def norm(a,frac):
    g=np.array(a.convert('L'),np.float32);lo,hi=np.quantile(g,[.07,.95])
    if hi-lo<22:return None
    z=np.clip((g-lo)/(hi-lo),0,1);m=z>=frac
    yy,xx=np.where(m)
    if not len(xx):return None
    t,b,l,r=yy.min(),yy.max()+1,xx.min(),xx.max()+1;w,h=r-l,b-t
    if not 2<=h<=18 or not 3<=w<=65:return None
    p=Image.fromarray(np.uint8(z[t:b,l:r]*255),'L').resize((56,20),Image.Resampling.BILINEAR)
    q=np.asarray(p,np.float32).reshape(-1)/255;q-=q.mean();n=float(np.linalg.norm(q))
    if n<.05:return None
    return q/n,w/h
def render(text,fontpath,height,index=0):
    f=ImageFont.truetype(fontpath,40,index=index);b=f.getbbox(text);p=Image.new('L',(b[2]-b[0]+8,b[3]-b[1]+8),0)
    ImageDraw.Draw(p).text((-b[0]+4,-b[1]+4),text,font=f,fill=255);q=np.array(p);a=np.where(q>0);p=p.crop((a[1].min(),a[0].min(),a[1].max()+1,a[0].max()+1))
    W=max(3,round(p.width*height/p.height));out=Image.new('L',(W+4,height+4),20);out.paste(p.resize((W,height),Image.Resampling.LANCZOS),(2,2));return out
@functools.lru_cache(maxsize=1)
def bank():
    vec=[];rat=[];names=[];kind=[]
    for truth,words in ((True,POSITIVE),(False,NEGATIVE)):
        for s in words:
            fonts=CJK if any(ord(c)>10000 for c in s) else LATIN
            for f in fonts:
                if not Path(f).is_file():continue
                for h in (4,6,8,10):
                    for q in (.38,.58):
                        n=norm(render(s,f,h),q)
                        if n is None:continue
                        v,r=n;vec.append(v);rat.append(r);names.append(s);kind.append(truth)
    return np.stack(vec),np.array(rat),np.array(kind),names
def glyph_read(crop):
    M,R,K,N=bank();views=[]
    for frac in (.40,.58):
        r=norm(crop,frac)
        if r is None:return None,views
        v,a=r;sim=np.einsum('ij,j->i',M,v)-.10*np.abs(np.log(np.maximum(R,.1)/a));P=np.where(K,sim,-9);Q=np.where(~K,sim,-9);i=int(P.argmax());b=float(P[i]);n=float(Q.max());views.append({'label':N[i],'score':b,'negative_score':n,'margin':b-n})
    # Thresholds are preliminary only, deliberately require two threshold
    # views and a margin against similarly shaped nonlevel vocabulary.
    a,b=views
    if a['label'].casefold().rstrip('.')==b['label'].casefold().rstrip('.') and min(x['score'] for x in views)>=.77 and min(x['margin'] for x in views)>=.075:return a['label'],views
    return None,views
