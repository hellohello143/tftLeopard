"""Diagnostic source-scoped, normalized card rail gate; never occupancy truth."""
import hashlib,io,time
import numpy as np
from PIL import Image
BASE=(1000,525)
PROFILE='reviewed-five-card-rendered-v1'
def empty(reason):return {'status':reason,'slots':[],'occupancy':'unknown','shop_visibility':'unknown','ownership':None}
def propose(raw,expected_sha,*,reviewed_viewport=None,profile=None):
 if hashlib.sha256(raw).hexdigest()!=expected_sha:raise ValueError('source SHA mismatch')
 if profile!=PROFILE or reviewed_viewport is None:return empty('missing_reviewed_profile_or_viewport')
 im=Image.open(io.BytesIO(raw)).convert('RGB')
 v=reviewed_viewport
 if not isinstance(v,(tuple,list)) or len(v)!=4 or any(type(z) is not int for z in v):raise ValueError('invalid viewport')
 l,t,r,b=v;w=r-l;h=b-t
 if not (0<=l<r<=im.width and 0<=t<b<=im.height) or w<500 or h<263:return empty('unsupported_viewport')
 if abs(h-w*BASE[1]/BASE[0])>1.:return empty('unsupported_aspect')
 gray=np.asarray(im.convert('L'),dtype=np.float32)
 # Source coordinates throughout: no image warp or full-frame resize.
 def X(x):return l+round(x*w/BASE[0])
 def Y(y):return t+round(y*h/BASE[1])
 def box(a,c,d,e):return [X(a),Y(c),X(d),Y(e)]
 def rect(a,c,d,e):
  x0,y0,x1,y1=box(a,c,d,e)
  if not (l<=x0<x1<=r and t<=y0<y1<=b):raise ValueError('invalid normalized template')
  return gray[y0:y1,x0:x1]
 # At scaled raster sizes, compare one source row nearest each canonical rail line.
 rail=gray[Y(445),X(299):X(791)]-gray[Y(447),X(299):X(791)]
 rail_support=float(np.mean(rail>=18))
 dark=0; contrasted=0
 for j in range(4):
  e=395+99*j
  gap=rect(e,460,e+3,501);a=rect(e-8,460,e-3,501);b0=rect(e+6,460,e+11,501)
  dark+=int(np.mean(gap<50)>=.60)
  contrasted+=int(np.mean(np.maximum(a.mean(1),b0.mean(1))-gap.mean(1)>=8)>=.60)
 status='localized_profile_candidate' if dark>=3 and contrasted>=2 and rail_support>=.60 else 'rail_or_gap_support_withheld'
 out=empty(status)
 out['anchor_support']={'dark_gap_count':dark,'contrasted_gap_count':contrasted,'horizontal_rail_fraction':rail_support}
 if status=='localized_profile_candidate':
  out['slots']=[{'slot':i,'bbox_xyxy':box(299+99*i,450,395+99*i,525),'status':'geometry_candidate'} for i in range(5)]
 return out
def iou(a,b):
 ax,ay,ar,ab=a;bx,by,br,bb=b
 inter=max(0,min(ar,br)-max(ax,bx))*max(0,min(ab,bb)-max(ay,by))
 return inter/((ar-ax)*(ab-ay)+(br-bx)*(bb-by)-inter)
