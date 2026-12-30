"""Original geometric scene generator. No Riot assets, fonts, screenshots or media."""
import io, json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
# Each split has disjoint RNG/family IDs; heldout varies geometry/palettes.
FIELDS=("round","level","gold","shop")
SPLITS={"train":(100000,2200,0,24),"val":(200000,440,24,32),"test":(300000,600,32,44)}
SIZES=((480,270),(640,360),(640,640),(768,432),(720,480),(960,540),(1280,720),(512,384),(800,500))
def rgb(rng, base, amp=24):
 return tuple(int(x) for x in np.clip(np.array(base)+rng.integers(-amp,amp+1,3),0,255))
def box_bounded(b,w,h):
 x0,y0,x1,y1=b
 return (max(0,int(x0)),max(0,int(y0)),min(w,int(x1)),min(h,int(y1)))
def intersect(a,b):
 return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def norm(b,w,h):
 return [round(b[0]/w,6),round(b[1]/h,6),round(b[2]/w,6),round(b[3]/h,6)]
def draw_text(d,b,text,color):
 # Built-in default font: generic synthetic digits, not game typography. 
 fw=max(6,round((b[3]-b[1])*.64))
 f=ImageFont.load_default(size=fw)
 d.text(((b[2]+b[0])/2,(b[3]+b[1])/2),text,font=f,fill=color,anchor="mm")
def generate(split,index):
 start,count,fl,fh=SPLITS[split]
 if not 0<=index<count: raise ValueError(index)
 seed=start+index; rng=np.random.default_rng(seed)
 family=int(rng.integers(fl,fh)); frng=np.random.default_rng(500+family)
 w,h=SIZES[int(rng.integers(0,len(SIZES)))]
 layout=str(rng.choice(['desktop','shifted','mobile','letterbox','tall'],p=[.36,.21,.18,.13,.12]))
 letter=int(h*rng.uniform(.035,.095)) if layout=='letterbox' else 0
 left=int(w*rng.uniform(.015,.05)) if layout=='letterbox' else 0
 vp=(left,letter,w-left,h-letter); W=vp[2]-vp[0]; H=vp[3]-vp[1]
 def rect(x,y,a,b):
  return box_bounded((left+W*x,letter+H*y,left+W*a,letter+H*b),w,h)
 base=frng.integers(20,170,3); hud=frng.integers(9,69,3); edge=frng.integers(100,220,3)
 ink=tuple(int(x) for x in frng.integers(155,255,3))
 # Family-level independent original background tile, per-frame playfield detail.
 low=rng.integers(0,255,size=(15,24,3),dtype=np.uint8)
 low=((low.astype(np.float32)*.27+np.asarray(base)*.73)).astype(np.uint8)
 frame=Image.fromarray(low).resize((w,h),Image.Resampling.BICUBIC); d=ImageDraw.Draw(frame)
 if letter: 
  d.rectangle((0,0,w,letter),fill=(8,8,9));d.rectangle((0,h-letter,w,h),fill=(8,8,9));d.rectangle((0,0,left,h),fill=(8,8,9));d.rectangle((w-left,0,w,h),fill=(8,8,9))
 # Original hex-field geometry at varying perspective and lighting.
 for j in range(4):
  for i in range(7):
   x=.24+i*.074+(j%2)*.035; y=.33+j*.087
   p=[(x-.035,y-.02),(x,y-.04),(x+.035,y-.02),(x+.035,y+.02),(x,y+.04),(x-.035,y+.02)]
   d.polygon([(left+int(a*W),letter+int(b*H)) for a,b in p],fill=rgb(rng,base,35),outline=rgb(rng,base,52),width=max(1,round(h*.002)))
 for _ in range(int(rng.integers(4,24))):
  x,y=rng.uniform(.15,.84),rng.uniform(.22,.73)
  b=rect(x,y,x+rng.uniform(.015,.045),y+rng.uniform(.025,.065))
  d.ellipse(b,fill=rgb(rng,base,90),outline=rgb(rng,edge,26))
 # Side decorations stay unrelated to actual HUD presence.
 for _ in range(int(rng.integers(3,12))):
  x=float(rng.choice([.02,.91])); y=float(rng.uniform(.13,.73))
  d.rounded_rectangle(rect(x,y,x+.055,y+.04),radius=max(1,int(h*.008)),fill=rgb(rng,hud),outline=rgb(rng,edge))
 state={}; boxes={}; draw_boxes={}
 scene=str(rng.choice(['game_ui','game_no_shop','non_game','partial_ui'],p=[.58,.15,.13,.14]))
 if scene=='non_game':
  # Non-game and fake menu with plausible top/bottom horizontal panels; prevents pure darkness shortcut.
  if rng.random()<.6:
   for _ in range(10):
    x,y=rng.uniform(.04,.75),rng.uniform(.07,.80)
    d.rectangle(rect(x,y,x+rng.uniform(.05,.24),y+.04),fill=rgb(rng,hud,45),outline=rgb(rng,edge,35))
  else:
   d.rectangle(rect(.03,.05,.97,.94),fill=rgb(rng,base,35))
   draw_text(d,rect(.12,.35,.88,.55),"MENU",ink)
 # Anchor placements with variable scale, mobile and shifted layouts.
 shift=float(rng.uniform(-.09,.09) if layout=='shifted' else rng.uniform(-.028,.028))
 sy=float(rng.uniform(-.072,.02) if layout in ('mobile','tall') else rng.uniform(-.018,.018))
 ry=.034+float(rng.uniform(-.012,.040)); cx=.43+shift+float(rng.uniform(-.018,.05))
 lx=(.12+shift) if layout not in ('mobile','tall') else (.07+shift*.5)
 gx=(.47+shift*.5) if layout not in ('mobile','tall') else (.40+shift)
 y=.822+sy
 if layout=='desktop': y+=float(rng.uniform(-.008,.012))
 font_scale=float(rng.uniform(.70,1.65)); rw=.048*font_scale; rh=.027*font_scale
 proposed={"round":rect(cx-rw,ry,cx+rw,ry+rh),"level":rect(lx,y,lx+.045*font_scale,y+.035*font_scale),"gold":rect(gx,y,gx+.052*font_scale,y+.035*font_scale),"shop":rect(.19+shift*.5,y+.046,.88+shift*.25,min(.985,y+.165))}
 if layout in ('mobile','tall') and rng.random()<.25:
  proposed['shop']=rect(.27,y+.04,.98,min(.985,y+.145))
 # Dark band motifs are generic, with varied panel styles and randomized contrast.
 for k in FIELDS:
  present=scene!='non_game' and (k!='shop' or scene!='game_no_shop') and (scene!='partial_ui' or rng.random()<.65)
  state[k]='visible' if present else 'absent'
  boxes[k]=norm(proposed[k],w,h) if present else None
  if k=='shop' and present: state[k]=str(rng.choice(['empty','partial','occupied'],p=[.12,.36,.52]))
 if any(state[k]=='visible' for k in ('level','gold')):
  b=rect(max(0,lx-.015),y-.012,.89+shift*.25,y+.041*font_scale)
  d.rounded_rectangle(b,radius=max(0,int(h*.008)),fill=rgb(rng,hud,10),outline=rgb(rng,edge,32),width=max(1,int(h*.002)))
 if state['round']=='visible':
  d.rounded_rectangle(rect(cx-.13,ry-.006,cx+.20,ry+rh+.006),radius=max(1,int(h*.008)),fill=rgb(rng,hud,12),outline=rgb(rng,edge,26),width=max(1,int(h*.002)))
  for n in range(5):
   d.polygon([(int(left+W*(cx+.065+n*.025)),int(letter+H*(ry+.006))),(int(left+W*(cx+.077+n*.025)),int(letter+H*(ry+rh*.68))),(int(left+W*(cx+.063+n*.025)),int(letter+H*(ry+rh*.90)))],fill=rgb(rng,edge,22))
 for k in ('round','level','gold'):
  if state[k]=='visible':
   b=proposed[k];d.rectangle(b,fill=rgb(rng,hud,10))
   val=f"{rng.integers(1,9)}-{rng.integers(1,8)}" if k=='round' else str(rng.integers(1,11) if k=='level' else rng.integers(0,100))
   draw_text(d,b,val,rgb(rng,ink,25))
 slot_state=[]
 if state['shop'] in ('empty','partial','occupied'):
  x0,y0,x1,y1=proposed['shop'];sw=(x1-x0)/5
  slot_state=[False]*5 if state['shop']=='empty' else ([True]*5 if state['shop']=='occupied' else [bool(x) for x in rng.integers(0,2,5)])
  if state['shop']=='partial' and (all(slot_state) or not any(slot_state)): slot_state=[True,False,True,False,False]
  for i,filled in enumerate(slot_state):
   a,b=int(x0+i*sw),int(x0+(i+1)*sw)-max(1,int(.004*w)); pad=max(1,int(.006*h))
   if b<=a or y1-y0<5: continue
   d.rectangle((a,y0,b,y1),fill=rgb(rng,hud,16),outline=rgb(rng,edge,35),width=max(1,int(.003*h)))
   if filled:
    d.rectangle((a+pad,y0+pad,b-pad,max(y0+pad,y1-int(.027*h))),fill=rgb(rng,base,75))
    d.ellipse((a+sw*.20,y0+pad,a+sw*.69,max(y0+pad,y1-int(.031*h))),fill=rgb(rng,edge,45))
    d.line((a+pad,y1-pad,b-pad,y1-pad),fill=rgb(rng,edge,24),width=max(1,pad//2))
 # Source layout overlay(s), explicit covered gold/level/round and shop examples.
 overlays=[]
 if rng.random()<.25:
  k=str(rng.choice(FIELDS)); b=proposed[k]
  overlays.append(box_bounded((b[0]-int(.025*w),b[1]-int(.015*h),b[2]+int(.025*w),b[3]+int(.02*h)),w,h))
 if rng.random()<.25:
  x,y=rng.uniform(.03,.70),rng.uniform(.03,.82)
  overlays.append(rect(x,y,min(.97,x+rng.uniform(.12,.34)),min(.98,y+rng.uniform(.10,.31))))
 for b in overlays:
  d.rectangle(b,fill=rgb(rng,(25,28,34),22),outline=rgb(rng,edge,35),width=max(1,int(.003*h)))
  for f in range(3):
   bx=(b[0]+3,b[1]+3+f*max(2,int(.015*h)),b[2]-3,b[1]+5+f*max(2,int(.015*h)))
   if bx[2]>bx[0] and bx[3]<b[3]:d.rectangle(bx,fill=rgb(rng,edge,40))
 for k,b in proposed.items():
  if state[k]!='absent' and any(intersect(b,o)>=(b[2]-b[0])*(b[3]-b[1])*.12 for o in overlays): 
   state[k]='obscured';boxes[k]=None
 if state['shop'] not in ('empty','partial','occupied'):slot_state=None
 quality=str(rng.choice(['native','compressed','blurred','dim'],p=[.48,.25,.15,.12]))
 if quality=='compressed':
  bf=io.BytesIO();frame.save(bf,format='JPEG',quality=int(rng.integers(30,70)));bf.seek(0);frame=Image.open(bf).convert('RGB')
 elif quality=='blurred':frame=frame.filter(ImageFilter.GaussianBlur(radius=float(rng.uniform(.4,1.8))))
 elif quality=='dim':frame=ImageEnhance.Brightness(frame).enhance(float(rng.uniform(.46,.8)))
 meta=dict(sample_id=f"synthetic-{seed}",split=split,rng_seed=seed,style_family=family,dimensions=[w,h],layout=layout,viewport_xyxy=norm(vp,w,h),scene=scene,quality=quality,states=state,boxes_xyxy=boxes,shop_slot_occupied=slot_state,overlay_boxes_xyxy=[norm(o,w,h) for o in overlays],dataset_class='synthetic',contained_assets='original_geometry_and_builtin_font',rights_scope='project-generated-research-fixture',parent_capture_id=None)
 return frame,meta
if __name__=='__main__':
 p=Path('preview-demo.png');generate('train',7)[0].save(p);print(p)
