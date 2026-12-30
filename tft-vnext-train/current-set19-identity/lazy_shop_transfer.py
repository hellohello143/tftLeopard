"""Identity-first exact logical short-circuit of frozen lowres branch.

This changes work performed, not thresholds or identity evidence. Price may
intentionally be unobserved when not essential; explicit all_prices mode
retains price coverage. Review-only output, no trusted canonical ID.
"""
import time
import numpy as np
from small_raster_transfer import UpperArt,upper_rescue
from lowres_price_multiview import read_price_views
from fast_shop_geometry import locate_fast
from trait_icon_diagnostic import query
class LazyTransfer:
 def __init__(self,auto):
  self.auto=auto;self.upper=UpperArt(auto.matcher)
 def frame(self,im,all_prices=False):
  if type(all_prices) is not bool:raise ValueError('explicit boolean price policy')
  start=time.perf_counter_ns()
  if im.size!=(640,360):return {'slots':[],'geometry':{'status':'unsupported_native_size'},'total_ms':0}
  geo=locate_fast(im);rows=[]
  for b in geo['slots']:
   crop=im.crop(b['art']);art=self.auto.matcher.predict(crop,self.auto.th)
   base=art['canonical_id'];u=None;fused=base;expected=None;price=None
   if base is None:
    u=upper_rescue(art,self.upper.rank(crop));fused=u
    if fused is None:
     keys=[]
     for bb in b['icons']:
      v=query(im.crop(bb))
      if v is not None:keys.append(self.auto.keys[int(np.argmax(self.auto.bank@v))])
     idx=self.auto.index;top=art['ranked'][0][0]
     if len(set(keys))==2 and all(not idx.traits[k]['context_variable_or_progression'] for k in keys):
      k1,k2=keys;members=set(idx.traits[k1]['canonically_associated_ids'])&set(idx.traits[k2]['canonically_associated_ids'])
      pr=idx.prices.get(top)
      # Exactly the prior possible=={art top1} criterion, reordered:
      # If no price can satisfy it, no OCR result could affect the ID.
      if type(pr) is int and 1<=pr<=7 and {i for i in members if idx.prices.get(i)==pr}=={top}:expected=pr
   needed=expected is not None
   if all_prices or needed:
    price=read_price_views(im,b['price'],self.auto.ocr)
    status='attempted_read' if price is not None else 'attempted_abstain'
   else:status='not_attempted_identity_only'
   if needed and price==expected:fused=art['ranked'][0][0]
   rows.append({'slot':b['slot'],'price':price,'price_status':status,'art_upper':base or u,'fused':fused,'canonical_id':None,'price_required_for_identity':needed})
  return {'geometry':geo,'slots':rows,'total_ms':(time.perf_counter_ns()-start)/1e6}
