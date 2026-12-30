"""Original geometric icons and panels; no game assets, no learned visuals from real sources."""
from __future__ import annotations
import io,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
STATES=['empty','occupied','unknown']
def rc(rng,low=18,high=245):return tuple(int(x) for x in rng.integers(low,high,size=3))
def draw_scene(seed,profile='train'):
    rng=np.random.default_rng(seed); challenge=profile=='challenge'
    W,H=(640,360) if not challenge else [(480,270),(854,480),(960,540)][seed%3]
    base=rng.integers(22,105,3).astype(float)
    cloud=np.asarray(Image.fromarray(rng.normal(0,18,(24,36)).astype(np.float32)).resize((W,H),Image.Resampling.BICUBIC))
    bg=np.clip(base+cloud[:,:,None]+rng.normal(0,5,(H,W,1)),0,255).astype(np.uint8)
    canvas=Image.fromarray(bg);d=ImageDraw.Draw(canvas)
    for _ in range(36 if not challenge else 75):
        x=int(rng.integers(10,W-5));y=int(rng.integers(5,H-5));z=int(rng.integers(3,25))
        c=tuple(np.clip(base+rng.integers(-40,85,3),0,255).astype(int))
        d.line((x,y,x+z,y+z//3),fill=c,width=int(rng.integers(1,4)))
    hints=[];groups=[];occupied=[]
    n_groups=int(rng.integers(3,7))
    def icon(rect,symbol):
        x0,y0,x1,y1=rect;s=x1-x0;col=rc(rng,60,255);secondary=rc(rng,45,255);back=rc(rng,35,190)
        d.rectangle((x0+1,y0+1,x1-2,y1-2),fill=back)
        m=max(2,s//5);cx=(x0+x1)//2;cy=(y0+y1)//2
        if symbol==0:d.ellipse((x0+m,y0+m,x1-m,y1-m),fill=col,outline=secondary,width=max(1,s//10))
        elif symbol==1:d.polygon([(cx,y0+m),(x1-m,y1-m),(x0+m,y1-m)],fill=col,outline=secondary)
        elif symbol==2:
            d.line((x0+m,y1-m,x1-m,y0+m),fill=col,width=max(2,s//4));d.line((x0+m,y0+m,x1-m,y1-m),fill=secondary,width=max(1,s//8))
        elif symbol==3:
            d.rectangle((x0+m,y0+m,cx,cy),fill=col);d.rectangle((cx,cy,x1-m,y1-m),fill=secondary)
        elif symbol==4:d.polygon([(cx,y0+2),(x1-2,cy),(cx,y1-2),(x0+2,cy)],fill=col,outline=secondary)
        else:
            for k in range(3):d.line((x0+m,y0+m+k*max(2,s//5),x1-m,y0+m+k*max(2,s//5)),fill=(col if k!=1 else secondary),width=max(1,s//7))
    for gid in range(n_groups):
        size=int(rng.integers(10,26) if not challenge else rng.integers(7,35))
        gap=int(rng.integers(1,7));kind='inventory' if gid==0 or (gid==1 and rng.random()<.4) else 'equipped'
        n=int(rng.integers(4,9)) if kind=='inventory' else int(rng.integers(2,5))
        vertical=(kind=='inventory' and rng.random()<.3)
        gw=size if vertical else n*size+(n-1)*gap;gh=n*size+(n-1)*gap if vertical else size
        if gw>W-20 or gh>H-20:continue
        for _ in range(100):
            x=int(rng.integers(6,W-gw-6));y=int(rng.integers(6,H-gh-6))
            b=(x-4,y-4,x+gw+4,y+gh+4)
            if not any(max(b[0],q[0])<min(b[2],q[2]) and max(b[1],q[1])<min(b[3],q[3]) for q in occupied):break
        else:continue
        occupied.append(b)
        if rng.random()<.78:d.rounded_rectangle((x-3,y-3,x+gw+2,y+gh+2),radius=2,fill=rc(rng,6,36),outline=rc(rng,30,115))
        owner=f'sim-owner-{seed}-{gid}' if kind=='equipped' else None
        ambiguity=kind=='equipped' and rng.random()<(.18 if not challenge else .28)
        # Invented owner glyph above/below item bar, no relation inferred from pixels.
        if owner and y>26:
            cx=x+gw//2;d.ellipse((cx-7,y-25,cx+7,y-9),fill=rc(rng,40,200));d.rectangle((cx-3,y-10,cx+3,y-5),fill=rc(rng))
        for i in range(n):
            xx=x if vertical else x+i*(size+gap);yy=y+i*(size+gap) if vertical else y
            rect=(xx,yy,xx+size,yy+size)
            state=str(rng.choice(STATES,p=[.42,.47,.11] if not challenge else [.34,.42,.24]))
            # Draw empty slot background; some empties retain faint etched center placeholder.
            frame=rc(rng,40,160) if rng.random()<.6 else rc(rng,100,240)
            d.rectangle((xx,yy,xx+size-1,yy+size-1),fill=rc(rng,7,50),outline=frame,width=max(1,size//16))
            if state=='occupied' or (state=='unknown' and rng.random()<.55):icon(rect,int(rng.integers(0,6)))
            elif rng.random()<.6:
                d.line((xx+size//4,yy+size//2,xx+3*size//4,yy+size//2),fill=rc(rng,32,76),width=1)
            if state=='unknown':
                # Occlusion deliberately covers significant slot content, never treated as empty.
                cover=int(rng.integers(max(2,size//2),size+1));style=int(rng.integers(0,3))
                c=rc(rng,20,120)
                if style==0:d.rectangle((xx,yy,xx+cover,yy+size-1),fill=c,outline=tuple(min(255,k+25) for k in c))
                elif style==1:d.rectangle((xx,yy,xx+size-1,yy+cover),fill=c)
                else:d.ellipse((xx-1,yy-1,xx+size,yy+size),fill=c)
            # Upstream candidate slot geometry with independent jitter and scale error.
            delta=max(1,int(size*(.17 if not challenge else .28)))
            dx=int(rng.integers(-delta,delta+1));dy=int(rng.integers(-delta,delta+1))
            hs=max(5,int(size*rng.uniform(.82,1.20 if not challenge else 1.34)))
            cx=xx+size/2+dx;cy=yy+size/2+dy
            hb=[max(0,cx-hs/2),max(0,cy-hs/2),min(W,cx+hs/2),min(H,cy+hs/2)]
            candidates=[] if not owner else [owner] if not ambiguity else [owner,f'other-owner-{seed}-{gid}']
            hints.append({'hint_id':f'{seed}:{gid}:{i}','hint_xyxy':hb,'slot_kind':kind,'container_id':f'sim-container-{seed}-{gid}','slot_index':i,'geometry_source':'simulated_noisy_hint',
              'geometry_verified':True,'owner_candidate_ids':candidates,'owner_relation_evidenced':bool(owner and not ambiguity),'truth_state':state,'truth_xyxy':list(rect),'truth_owner_candidate':owner if owner and not ambiguity else None})
    # Cosmetic distractors remain outside true hints; don't assume geometry from every bright patch.
    if rng.random()<.55:canvas=canvas.filter(ImageFilter.GaussianBlur(float(rng.uniform(.1,.75 if not challenge else 1.55))))
    if challenge and rng.random()<.45:
        sz=(max(100,int(W*rng.uniform(.56,.92))),max(70,int(H*rng.uniform(.56,.92))))
        canvas=canvas.resize(sz,Image.Resampling.LANCZOS).resize((W,H),Image.Resampling.BILINEAR)
    bio=io.BytesIO();canvas.save(bio,format='JPEG',quality=int(rng.integers(55 if not challenge else 28,98)));bio.seek(0)
    return np.asarray(Image.open(bio).convert('RGB')),hints
