"""Prospective low-resolution review-only candidate branch; native 640×360 only."""
import numpy as np
from icon_retrieval import features,crop_fraction
from lowres_price_multiview import read_price_views
from auto_shop_geometry import locate
from trait_icon_diagnostic import query
import time
class UpperArt:
 def __init__(self,matcher):
  self.ids=matcher.ids;v=[]
  for cid in self.ids:
   im=matcher.originals[(cid,'splash')]
   v.append([features(crop_fraction(im.crop((0,0,im.width,round(im.height*frac))),sx)) for frac in (.65,.75,.85) for sx in (1.0,.85)])
  self.bank=np.asarray(v,np.float32)
 def rank(self,im):
  a=im.crop((0,0,im.width,round(im.height*.70)));s=(self.bank@features(a)).max(1);ix=np.argsort(-s,kind='stable')
  return self.ids[ix[0]],float(s[ix[0]]),float(s[ix[0]]-s[ix[1]])
def upper_rescue(p,u):
 return p['ranked'][0][0] if p['canonical_id'] is None and p['ranked'][0][0]==u[0] and p['similarity']>=.70 and p['margin']>=.035 and u[1]>=.70 and u[2]>=.04 else None
class Transfer:
 def __init__(self,auto):
  self.auto=auto;self.upper=UpperArt(auto.matcher)
 def frame(self,im):
  start=time.perf_counter_ns()
  if im.size!=(640,360):return {'slots':[],'geometry':{'status':'unsupported_native_size'},'total_ms':0}
  geo=locate(im);rows=[]
  for b in geo['slots']:
   crop=im.crop(b['art']);art=self.auto.matcher.predict(crop,self.auto.th)
   price=read_price_views(im,b['price'],self.auto.ocr)
   base=art['canonical_id'];u=None;fused=base
   if base is None:
    u=upper_rescue(art,self.upper.rank(crop));fused=u
    if fused is None and price is not None:
     keys=[]
     for bb in b['icons']:
      v=query(im.crop(bb))
      if v is not None:keys.append(self.auto.keys[int(np.argmax(self.auto.bank@v))])
     idx=self.auto.index
     if len(set(keys))==2 and all(not idx.traits[k]['context_variable_or_progression'] for k in keys):
      k1,k2=keys;c={i for i in set(idx.traits[k1]['canonically_associated_ids'])&set(idx.traits[k2]['canonically_associated_ids']) if idx.prices.get(i)==price}
      if c=={art['ranked'][0][0]}:fused=next(iter(c))
   rows.append({'slot':b['slot'],'price':price,'art_upper':base or u,'fused':fused,'canonical_id':None})
  return {'geometry':geo,'slots':rows,'total_ms':(time.perf_counter_ns()-start)/1e6}
