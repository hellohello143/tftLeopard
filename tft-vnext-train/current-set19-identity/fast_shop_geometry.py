"""Bit-equivalent standard layout proposal optimizer (separate from frozen heldout path).

Precompute dark-column vertical integral on the exact native shop crop,
rather than repeated boolean arrays. Preserve original float32 percentile
implementation exactly to avoid edge rounding differences. No threshold/profile changes.
"""
import numpy as np
from auto_shop_geometry import LEFT,BOUND,native_xyxy
def percentile_uint8(a,p):
 hist=np.bincount(a.ravel(),minlength=256);cum=np.cumsum(hist);rank=(a.size-1)*p/100
 lo=int(np.floor(rank));hi=int(np.ceil(rank))
 v0=int(np.searchsorted(cum,lo,side='right'));v1=int(np.searchsorted(cum,hi,side='right'))
 return v0+(rank-lo)*(v1-v0)
def locate_fast(im):
 w,h=im.size
 if (w,h) not in ((1280,720),(640,360)):return {'status':'unsupported_native_size','slots':[]}
 scale=w/1280
 def x(v):return int(round(v*scale))
 def y(v):return int(round(v*scale))
 yl,yr=y(624),y(691);xl,xr=x(314)-1,x(997)+2
 # Only the expected divider search band. Crop then grayscale is pixel-local.
 gray=np.asarray(im.crop((xl,yl,xr,yr)).convert('L'),dtype=np.uint8)
 dark=(gray<50).astype(np.int32)
 integral=np.pad(dark.cumsum(0).cumsum(1),((1,0),(1,0)))
 def sum_rect(top,bottom,left,right):
  top-=yl;bottom-=yl;left-=xl;right-=xl
  return int(integral[bottom,right]-integral[top,right]-integral[bottom,left]+integral[top,left])
 candidates=[]
 for dx in range(-4,5,2):
  for dy in range(-4,5,2):
   top,bottom=y(628+dy),y(687+dy);vals=[]
   for col in BOUND:
    xx=x(col+dx);l=max(0,xx-1);r=min(w,xx+2);vals.append(sum_rect(top,bottom,l,r)/((bottom-top)*(r-l)))
   support=sum(v>=.60 for v in vals)
   score=float(np.mean(vals))-.006*(abs(dx)+abs(dy))
   candidates.append((support,score,-abs(dx)-abs(dy),dx,dy))
 support,score,_,dx,dy=max(candidates)
 if support<4:return {'status':'divider_support_withheld','slot_dividers':support,'slots':[]}
 slots=[]
 for i,left in enumerate(LEFT):
  def rect(l,t,r,b):return native_xyxy((left+l+dx,t+dy,left+r+dx,b+dy),w,h)
  art=rect(2,621,126,693);name=rect(2,696,96,718);price=rect(116,698,128,716);icons=[rect(6,658,20,672),rect(6,675,20,689)]
  a=np.asarray(im.crop(art).convert('RGB'),dtype=np.float32)
  dr=float(np.percentile(a,95)-np.percentile(a,5))
  slots.append({'slot':i,'art':art,'name':name,'price':price,'icons':icons,'dynamic_range':dr,'visibility':'candidate_only'})
 if max(s['dynamic_range'] for s in slots)<30:return {'status':'flat_shop_region_withheld','slots':[]}
 return {'status':'localized_profile_candidate','native_size':[w,h],'translation_canonical_px':[dx,dy],'slot_dividers':support,'slots':slots}
