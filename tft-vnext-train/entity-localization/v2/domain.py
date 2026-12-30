"""Additional independent procedural domain randomizer; not TFT renderings or screenshot-derived pixels."""
import io
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from synthetic import randcol

def draw_domain(seed,size=640):
    rng=np.random.default_rng(seed)
    W=H=size
    base=rng.integers(18,102,3).astype(np.float32)
    tile=rng.normal(0,24,(12,15)).astype(np.float32)
    cloud=np.asarray(Image.fromarray(tile).resize((W,H),Image.Resampling.BICUBIC))
    shade=rng.normal(0,8,(64,64)).astype(np.float32)
    grain=np.asarray(Image.fromarray(shade).resize((W,H),Image.Resampling.BILINEAR))
    rgb=np.clip(base+cloud[:,:,None]+grain[:,:,None]+rng.normal(0,6,(H,W,1)),0,255).astype(np.uint8)
    canvas=Image.fromarray(rgb);d=ImageDraw.Draw(canvas)
    for _ in range(int(rng.integers(40,90))):
        x,y=int(rng.integers(0,W)),int(rng.integers(0,H))
        w,h=int(rng.integers(4,100)),int(rng.integers(3,32))
        c=tuple(np.clip(base+rng.integers(-40,75,3),0,255).astype(int))
        d.line((x,y,x+w,y+h),fill=c,width=int(rng.integers(1,5)))
        if rng.random()<.35:d.ellipse((x,y,x+w,y+h),outline=c,width=1)
    units=[];placed=[]
    n=int(rng.integers(4,20))
    occupied=[]
    for i in range(n):
        bh=int(rng.integers(23,112));bw=int(rng.integers(10,max(13,int(bh*.85))))
        for _ in range(30):
            cx=int(rng.integers(20+bw,W-20-bw));y0=int(rng.integers(36,H-18-bh))
            if all(abs(cx-u)>max(bw,w)*.76 or abs(y0-v)>max(bh,h)*.83 for u,v,w,h in placed):break
        else:continue
        placed.append((cx,y0,bw,bh))
        x0=cx-bw//2;x1=x0+bw;y1=y0+bh
        c=randcol(rng,35,246);e=randcol(rng,20,220)
        variant=rng.integers(0,4)
        if variant==0:
            d.ellipse((x0,y0,x1-1,y1-1),fill=c,outline=e,width=2)
            d.polygon([(cx,y0),(x1-2,y0+bh//2),(cx,y1-1),(x0+2,y0+bh//2)],fill=e)
        elif variant==1:
            d.polygon([(cx,y0),(x1-1,y0+bh//3),(x1-1,y1-1),(cx,y1-bh//8),(x0,y1-1),(x0,y0+bh//3)],fill=c)
            d.rectangle((cx-bw//6,y0+bh//3,cx+bw//6,y1-1),fill=e)
        elif variant==2:
            d.ellipse((cx-bw//5,y0,cx+bw//5,y0+bh//4),fill=e)
            d.rounded_rectangle((x0,y0+bh//4,x1-1,y1-bh//4),radius=3,fill=c)
            d.line((x0+bw//4,y1-bh//4,x0,y1-1),fill=e,width=max(1,bw//7))
            d.line((x1-bw//4,y1-bh//4,x1-1,y1-1),fill=e,width=max(1,bw//7))
        else:
            d.polygon([(x0,y0+bh//3),(cx,y0),(x1-1,y0+bh//2),(x1-2,y1-1),(cx,y1-bh//5),(x0,y1-1)],fill=c,outline=e)
            d.ellipse((cx-bw//5,y0+bh//6,cx+bw//5,y0+bh//3),fill=e)
        # Add abstract internal streaks and bright decorative content.
        for _ in range(int(rng.integers(1,6))):
            a=int(rng.integers(x0,max(x0+1,x1-1)));b=int(rng.integers(y0,max(y0+1,y1-2)))
            d.line((a,b,min(x1-1,a+int(rng.integers(3,max(4,bw//2)))),min(y1-1,b+int(rng.integers(2,max(3,bh//3))))),fill=randcol(rng),width=int(rng.integers(1,4)))
        # Separate strip shape from body width: wider and narrower backing both allowed.
        full=int(rng.integers(13,63));bhbar=int(rng.integers(2,10))
        gap=int(rng.integers(-5,15));by=y0-gap-bhbar;bx=cx-full//2+int(rng.integers(-5,6))
        nfill=max(2,int(full*rng.uniform(.12,1.01)))
        bg=randcol(rng,10,55)
        border=int(rng.integers(0,3))
        if rng.random()<.83:
            d.rectangle((bx-border,by-border,bx+full-1+border,by+bhbar-1+border),fill=bg)
        if rng.random()<.75:
            c=(int(rng.integers(10,135)),int(rng.integers(95,255)),int(rng.integers(5,130)))
        else:
            c=(int(rng.integers(130,255)),int(rng.integers(5,110)),int(rng.integers(5,125)))
        # Slight horizontal gradients, thin segmentation gaps and dark lower outline.
        for i2 in range(nfill):
            offset=int(24*np.cos(i2/max(1,nfill)*3.14))+int(rng.integers(-10,11))
            cc=tuple(int(min(255,max(0,t+offset))) for t in c)
            d.line((bx+i2,by,bx+i2,by+bhbar-1),fill=cc,width=1)
        if nfill>18 and rng.random()<.38:
            sx=bx+int(rng.integers(nfill//3,max(nfill//3+1,nfill-2)))
            d.line((sx,by,sx,by+bhbar-1),fill=bg,width=1)
        units.append({'body_xyxy':(x0,y0,x1,y1),'marker_xyxy':(bx,by,bx+nfill,by+bhbar),'sim_id':i})
    # Hard negatives from unrelated UI/ornaments. Some contain actual marker-like strips with no unit.
    for _ in range(int(rng.integers(20,56))):
        x=int(rng.integers(8,W-65));y=int(rng.integers(6,H-22));w=int(rng.integers(6,56));h=int(rng.integers(2,12))
        if any(x<=u['body_xyxy'][2] and x+w>=u['body_xyxy'][0] and y<=u['body_xyxy'][3] and y+h>=u['marker_xyxy'][1] for u in units):continue
        c=(int(rng.integers(10,110)),int(rng.integers(100,255)),int(rng.integers(15,110))) if rng.random()<.52 else (int(rng.integers(130,255)),int(rng.integers(10,130)),int(rng.integers(10,125)))
        if rng.random()<.50:
            d.rounded_rectangle((x-1,y-2,x+w+10,y+h+2),radius=2,fill=randcol(rng,8,45))
        d.rectangle((x,y,x+w,y+h),fill=c)
    # Compression and scaling artifacts; method-independent, generic.
    if rng.random()<.65:canvas=canvas.filter(ImageFilter.GaussianBlur(float(rng.uniform(0,1.4))))
    if rng.random()<.27:
        side=int(rng.integers(380,620));canvas=canvas.resize((side,side),Image.Resampling.LANCZOS).resize((W,H),Image.Resampling.BILINEAR)
    bio=io.BytesIO();canvas.save(bio,format='JPEG',quality=int(rng.integers(30,99)));bio.seek(0)
    return np.asarray(Image.open(bio).convert('RGB')),units
