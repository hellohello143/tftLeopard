"""Original procedural patterns (no TFT artwork). All coordinates zero-based half-open xyxy."""
from __future__ import annotations
import io
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

def randcol(rng,low=30,high=225):
    return tuple(int(x) for x in rng.integers(low,high+1,size=3))

def draw_scene(seed:int,profile:str='train',size:int=640):
    rng=np.random.default_rng(seed); W=H=size
    test=profile=='challenge'
    palette=[(38,46,64),(49,69,49),(69,48,57),(51,64,69),(75,67,41)] if not test else [(63,43,73),(42,71,74),(70,52,39),(35,59,39)]
    base=np.array(palette[int(rng.integers(len(palette)))],dtype=np.float32)
    # Smooth spatial noise on original abstract tile-like patterns.
    small=rng.normal(0,17,(20,20)).astype(np.float32)
    coarse=np.asarray(Image.fromarray(small).resize((W,H),Image.Resampling.BICUBIC))
    pix=np.clip(base[None,None,:]+coarse[:,:,None]+rng.normal(0,3,(H,W,1)),0,255).astype(np.uint8)
    canvas=Image.fromarray(pix); d=ImageDraw.Draw(canvas)
    for y in range(50,H-50,45 if test else 53):
        for x in range(28+(y//40%2)*20,W-30,49 if test else 62):
            shade=np.clip(base+rng.integers(-14,15,3),0,255).astype(int)
            d.polygon([(x-22,y),(x-11,y-16),(x+11,y-16),(x+22,y),(x+11,y+16),(x-11,y+16)],fill=tuple(shade),outline=tuple((shade*.75).astype(int)))
    # Background boxes, HUD and spark strips are hard negatives, not real game art.
    for _ in range(int(rng.integers(15,45) if not test else rng.integers(28,62))):
        x=int(rng.integers(4,W-70));y=int(rng.integers(5,H-20))
        ww=int(rng.integers(7,55));hh=int(rng.integers(2,22))
        c=randcol(rng,60,220)
        if rng.random()<.28:
            c=tuple([int(rng.integers(10,100)),int(rng.integers(135,245)),int(rng.integers(10,85))]) if rng.random()<.5 else tuple([int(rng.integers(140,245)),int(rng.integers(15,95)),int(rng.integers(10,95))])
        if rng.random()<.2:d.rounded_rectangle((x,y,x+ww,y+hh),radius=2,fill=(20,20,29))
        if rng.random()<.4:d.line([(x,y),(x+ww,y+int(rng.integers(-3,4)))],fill=c,width=int(rng.integers(1,5)))
        else:d.ellipse((x,y,x+ww,y+hh),fill=c)
    n=int(rng.integers(4,14) if not test else rng.integers(7,19))
    units=[]; placements=[]
    # Distinct units are mostly separated in training; allow dense overlap and partial occlusion in challenge.
    for i in range(n):
        bh=int(rng.integers(28,82) if not test else rng.integers(24,104))
        bw=int(rng.integers(max(12,bh//3),max(16,bh*2//3)))
        bar_w=int(rng.integers(max(13,int(.60*bw)),max(20,int(1.35*bw))))
        bar_h=int(rng.integers(3,8) if not test else rng.integers(2,9))
        gap=int(rng.integers(3,13))
        for j in range(30):
            cx=int(rng.integers(max(10,bw),W-max(10,bw)));cy=int(rng.integers(30,H-bh-20))
            if all(abs(cx-x)>max(bw,w)*(1.25 if not test else .60) or abs(cy-y)>max(bh,h)*(1.20 if not test else .60) for x,y,w,h in placements):break
        else:continue
        placements.append((cx,cy,bw,bh))
        x0=cx-bw//2;x1=x0+bw;y0=cy;y1=cy+bh
        body=(x0,y0,x1,y1)
        # Draw deliberately non-game silhouette: geometric polygon/mannequin variants.
        c=randcol(rng);accent=randcol(rng)
        d.ellipse((x0,y1-5,x1,y1+5),fill=(25,26,30))
        if rng.random()<.40:
            d.polygon([(cx,y0),(x1-1,y0+bh//3),(x1-1,y1-1),(x0,y1-1),(x0,y0+bh//3)],fill=c,outline=accent)
            d.ellipse((cx-bw//5,y0, cx+bw//5,y0+max(4,bh//4)),fill=accent)
        else:
            d.ellipse((x0,y0,x1-1,y1-1),fill=c,outline=accent,width=2)
            d.rectangle((cx-bw//4,y0+bh//6,cx+bw//4,y1-bh//6),fill=accent)
        # Bright body stripes mimic hard negative marker-like shapes.
        if rng.random()<.35:d.rectangle((x0+1,y0+bh//2,x1-2,y0+bh//2+int(rng.integers(2,6))),fill=(27,196,36))
        marker_top=y0-gap-bar_h;bx=cx-bar_w//2+int(rng.integers(-3,4)); by=marker_top
        # Black backing, tiny outline and a variable filled portion.
        d.rectangle((bx-2,by-2,bx+bar_w+1,by+bar_h+1),fill=(17,19,22))
        d.rectangle((bx,by,bx+bar_w-1,by+bar_h-1),fill=(43,42,48))
        fraction=float(rng.uniform(.38,1) if not test else rng.uniform(.18,1))
        fill=max(2,int(bar_w*fraction))
        col=(int(rng.integers(25,110)),int(rng.integers(140,245)),int(rng.integers(18,100))) if rng.random()<.73 else (int(rng.integers(145,245)),int(rng.integers(20,95)),int(rng.integers(15,88)))
        if rng.random()<(.07 if not test else .16):
            col=(122,140,181) # unsupported/unusual blue-gray: deliberately challenging.
        d.rectangle((bx,by,bx+fill-1,by+bar_h-1),fill=col)
        if rng.random()<.30:d.line((bx+1,by,bx+fill-1,by),fill=tuple(min(255,p+30) for p in col))
        units.append({'body_xyxy':body,'marker_xyxy':(bx,by,bx+fill,by+bar_h),'fill':fraction,'sim_id':i})
    # Overlay masks are present in the challenge; marker labels only retained if visible.
    if test and rng.random()<.25:
        x=int(rng.integers(8,W-125));y=int(rng.integers(12,H-100))
        d.rectangle((x,y,x+110,y+70),fill=(29,30,34),outline=(180,180,188),width=2)
        def covered(b):
            return (max(0,min(b[2],x+111)-max(b[0],x))*max(0,min(b[3],y+71)-max(b[1],y)))>0
        for u in units:
            if covered(u['marker_xyxy']):u['marker_occluded']=True
    if rng.random()<.6:canvas=canvas.filter(ImageFilter.GaussianBlur(float(rng.uniform(.15,.8 if not test else 1.2))))
    stream=io.BytesIO(); canvas.save(stream,format='JPEG',quality=int(rng.integers(56 if not test else 35,96)));stream.seek(0)
    return np.array(Image.open(stream).convert('RGB')),units
