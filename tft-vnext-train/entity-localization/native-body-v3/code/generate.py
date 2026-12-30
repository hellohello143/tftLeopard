"""Original procedural articulated proxies; never source game imagery.
No source pixels, body labels, icons or silhouettes used. Entirely geometric primitives."""
import io
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

def col(r,low=35,high=230):return tuple(int(x) for x in r.integers(low,high+1,3))
def bounds(x,y,w,h):return [round(x),round(y),round(x+w),round(y+h)]
def make(seed,profile='train',size=(1280,720)):
 r=np.random.default_rng(seed);w,h=size;scale=h/720
 palette=(r.integers(25,135,3)).astype(float)
 bg=np.asarray(Image.fromarray(r.normal(0,1,(18,32)).astype(np.float32)).resize(size,Image.Resampling.BICUBIC))
 pix=np.clip(palette[None,None,:]+bg[:,:,None]*r.uniform(9,28)+r.normal(0,2,(h,w,1)),0,255).astype(np.uint8)
 im=Image.fromarray(pix);d=ImageDraw.Draw(im)
 challenge=profile=='challenge'
 # Original abstract floor and geometric UI decoys; colors and board geometry randomized.
 step=int(r.integers(42,95)*scale);step=max(10,step)
 for y in range(0,h,step):
  for x in range(-step,w,step):
   xx=x+(y//step%2)*step//2;shade=tuple(int(v) for v in np.clip(palette+r.integers(-16,16,3),0,255))
   d.polygon([(xx,y),(xx+step//2,y-step//5),(xx+step,y),(xx+step//2,y+step//5)],fill=shade,outline=tuple(max(0,v-13) for v in shade))
 for _ in range(int(r.integers(10,30) if not challenge else r.integers(20,43))):
  x=int(r.integers(0,w-8));y=int(r.integers(0,h-8));bw=int(r.integers(7,100)*scale);bh=int(r.integers(5,55)*scale);b=bounds(x,y,bw,bh);c=col(r)
  kind=r.integers(0,5)
  if kind==0:d.rounded_rectangle(b,4,fill=c,outline=col(r))
  elif kind==1:d.ellipse(b,fill=c,outline=col(r),width=2)
  elif kind==2:d.line([(x,y),(x+bw,y+bh)],fill=c,width=max(1,int(3*scale)))
  elif kind==3:d.rectangle(b,fill=c,outline=col(r))
  else:d.polygon([(x,y+bh),(x+bw//2,y),(x+bw,y+bh)],fill=c)
 # A range of scale, articulated limb poses, side weapons, overlapping shadows.
 gt=[];center=[]
 n=int(r.integers(5,18) if not challenge else r.integers(7,22))
 for i in range(n):
  bh=int(r.choice([39,55,72,88,110,146,205],p=[.12,.19,.24,.20,.15,.07,.03])*scale*r.uniform(.85,1.13));bw=max(12,int(bh*r.uniform(.42,.96)))
  for _ in range(20):
   x=int(r.integers(12,max(13,w-bw-12)));y=int(r.integers(12,max(13,h-bh-12)))
   if all(abs(x-x2)>min(bw,bw2)*(.60 if challenge else .9) or abs(y-y2)>min(bh,bh2)*(.60 if challenge else .9) for x2,y2,bw2,bh2 in center):break
  else:continue
  center.append((x,y,bw,bh));c=col(r);accent=col(r);dark=tuple(max(0,v-60) for v in c);light=tuple(min(255,v+45) for v in c)
  cx=x+bw*.5;head_w=bw*r.uniform(.22,.42);head_h=bh*r.uniform(.13,.20);torso_w=bw*r.uniform(.42,.69);pose=r.uniform(-.13,.13)*bw
  # Object bbox represents visible proxy silhouette incl limbs, separate from its ground shadow/marker.
  d.ellipse(bounds(x+bw*.08,y+bh*.9,bw*.84,bh*.1),fill=(22,26,30))
  d.ellipse(bounds(cx-head_w/2+pose,y,head_w,head_h),fill=accent,outline=dark,width=max(1,int(2*scale)))
  d.polygon([(cx-torso_w/2,y+head_h*.9),(cx+torso_w/2,y+head_h*.9),(cx+bw*.24,y+bh*.55),(cx-bw*.27,y+bh*.55)],fill=c,outline=dark)
  # Legs and arms variable bent/raised. Draw actual limbs inside original bbox.
  thickness=max(2,round(bw*.14))
  d.line([(cx-torso_w*.25,y+bh*.52),(x+bw*.25,y+bh*.78),(x+bw*.18,y+bh-1)],fill=dark,width=thickness)
  d.line([(cx+torso_w*.24,y+bh*.53),(x+bw*.7,y+bh*.77),(x+bw*.83,y+bh-1)],fill=light,width=thickness)
  d.line([(cx-torso_w*.4,y+bh*.23),(x+bw*.16,y+bh*.42),(x+max(1,thickness/2),y+bh*r.uniform(.17,.68))],fill=accent,width=thickness)
  d.line([(cx+torso_w*.4,y+bh*.23),(x+bw*.85,y+bh*.45),(x+bw-max(1,thickness/2),y+bh*r.uniform(.10,.66))],fill=c,width=thickness)
  if r.random()<.55:d.line([(x+bw*.85,y+bh*.1),(x+bw*.98,y+bh*.68)],fill=light,width=max(2,thickness//2))
  if r.random()<.5:
   d.polygon([(cx-torso_w*.56,y+bh*.25),(cx+torso_w*.55,y+bh*.25),(x+bw*.85,y+bh*.8),(x+bw*.13,y+bh*.72)],fill=dark if r.random()<.5 else accent)
  # No marker on 55%, deliberate marker-independent positives; remaining have abstract bars.
  if y>14 and r.random()<.45:
   mw=int(bw*r.uniform(.5,1.2));my=y-int(r.integers(5,12)*scale);mh=max(2,int(r.integers(2,6)*scale));mx=int(cx-mw/2)
   d.rectangle((mx-2,my-2,mx+mw+2,my+mh+2),fill=(24,25,30))
   d.rectangle((mx,my,mx+max(2,int(mw*r.uniform(.25,1))),my+mh),fill=((55,180,75) if r.random()<.65 else (192,59,52)))
  gt.append([x,y,x+bw,y+bh])
 # Overlay occludes labels; discard significantly covered regions only.
 if challenge and r.random()<.55:
  x=int(r.integers(0,w-100));y=int(r.integers(0,h-100));a=[x,y,min(w,x+int(r.integers(80,300)*scale)),min(h,y+int(r.integers(50,180)*scale))];d.rectangle(a,fill=col(r,25,100),outline=col(r))
  gt=[b for b in gt if max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1])) < .25*(b[2]-b[0])*(b[3]-b[1])]
 if r.random()<.7:im=im.filter(ImageFilter.GaussianBlur(float(r.uniform(.1,1.1 if challenge else .65)*scale)))
 if r.random()<.8:
  bio=io.BytesIO();im.save(bio,format='JPEG',quality=int(r.integers(42 if challenge else 60,97)));bio.seek(0);im=Image.open(bio).convert('RGB')
 return np.asarray(im),gt
