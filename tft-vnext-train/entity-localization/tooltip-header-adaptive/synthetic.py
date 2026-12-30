"""Independent procedural panel layout diagnostic. No game artwork or screenshots used."""
from PIL import Image,ImageDraw
import numpy as np
from header import region
def scene(seed):
 rng=np.random.default_rng(seed);w=int(rng.integers(132,375));h=int(rng.integers(74,205));bg=tuple(rng.integers(4,28,3).tolist());im=Image.new('RGB',(w+16,h+16),(80,105,92));d=ImageDraw.Draw(im);l,t=8,8;outer=[l,t,l+w,t+h];d.rectangle(outer,fill=bg,outline=(42,54,65),width=1)
 side=int(rng.integers(max(12,int(h*.15)),max(14,int(h*.31))));x=l+int(rng.integers(3,8));y=t+int(rng.integers(3,8))
 def square(x,y,side):
  d.rectangle((x,y,x+side-1,y+side-1),fill=tuple(rng.integers(28,224,3).tolist()),outline=tuple(rng.integers(85,245,3).tolist()),width=2)
  d.ellipse((x+3,y+3,x+side-4,y+side-4),fill=tuple(rng.integers(64,252,3).tolist()))
 def fake_line(x,y,width):
  for j in range(0,width,5):
   height=int(rng.integers(3,8));d.rectangle((x+j,y,x+j+2,y+height),fill=(210,209,183))
 square(x,y,side);tx=x+side+int(rng.integers(3,13));ty=y+side//3;tw=max(20,min(w//2,l+w-tx-5));fake_line(tx,ty,tw)
 refs={'header_icon':[x,y,x+side,y+side],'header_line':[tx,ty,tx+tw,ty+8]}
 for yy in range(t+side+12,t+h-7,11):
  if yy>=t+h-int(h*.24) and seed%2==0:break
  fake_line(l+5,yy,min(w-10,int(rng.integers(max(10,w//3),max(11,w-12)))))
 if seed%2==0:
  side=max(11,min(int(h*.20),27));x=l+5;y=t+h-side-5;square(x,y,side)
  tx=x+side+3;ty=y+side//3;tw=min(w//3,l+w-tx-5);fake_line(tx,ty,tw);refs.update(footer_icon=[x,y,x+side,y+side],footer_line=[tx,ty,tx+tw,ty+8])
 return im,outer,refs
def cover(a,b):
 if a is None:return 0
 return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))/max(1,(b[2]-b[0])*(b[3]-b[1]))
def run():
 out=dict(sample_count=100,header_proposals=0,header_icon_contains80=0,header_line_contains80=0,footer_positive=0,footer_proposals_on_positive=0,footer_icon_contains80=0,footer_line_contains80=0,footer_absent=0,footer_candidates_on_absent=0)
 for s in range(700,800):
  im,outer,refs=scene(s);p=region(im,outer)
  if p['header']:
   out['header_proposals']+=1;out['header_icon_contains80']+=cover(p['header']['icon_bbox_candidate'],refs['header_icon'])>=.8;out['header_line_contains80']+=cover(p['header']['single_line_bbox_candidate'],refs['header_line'])>=.8
  if 'footer_icon' in refs:
   out['footer_positive']+=1
   if p['footer']:
    out['footer_proposals_on_positive']+=1;out['footer_icon_contains80']+=cover(p['footer']['icon_bbox_candidate'],refs['footer_icon'])>=.8;out['footer_line_contains80']+=cover(p['footer']['single_line_bbox_candidate'],refs['footer_line'])>=.8
  else:out['footer_absent']+=1;out['footer_candidates_on_absent']+=bool(p['footer'])
 return dict(scope='100 deterministic generated fake dark panels, no third-party imagery or real text. Exact procedural geometry, supplied panel crop only. No semantic recognition metric or real-game evidence.',result=out)
if __name__=='__main__':
 import json;print(json.dumps(run(),indent=2))
