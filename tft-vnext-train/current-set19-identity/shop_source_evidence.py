"""Offline source-bound shop evidence adapter for Atlas still sidecar.

Geometry and name/price outputs are proposals only. Never emits trusted
canonical identity, ownership, occupied/empty truth or timestamps.
"""
from __future__ import annotations
import hashlib,io,json,re,sys,time
from pathlib import Path
from PIL import Image
import numpy as np
from evaluate_auto_shop import AutoShop,ROOT,sha
from lazy_shop_transfer import LazyTransfer
from fast_shop_geometry import locate_fast
from trait_icon_diagnostic import query

def digest(s):return isinstance(s,str) and re.fullmatch(r'[0-9a-f]{64}',s) is not None
def roi(im,box):
 b=list(box);w,h=im.size
 if len(b)!=4 or not all(type(v) is int for v in b) or not 0<=b[0]<b[2]<=w or not 0<=b[1]<b[3]<=h:raise ValueError('invalid source ROI')
 return {'bbox_xyxy_px':b,'roi_sha256':sha(im.crop(b).convert('RGB').tobytes()),'hash_basis':'raw_rgb'}
def empty(reason):
 return [{'slot':i,'geometry':None,'identity_status':'unknown','identity_candidate':None,'canonical_id':None,'price_status':reason,'price_candidate':None,'occupancy':'unknown'}for i in range(5)]
def expected_price(auto,art,im,icons):
 keys=[]
 for bb in icons:
  v=query(im.crop(bb))
  if v is not None:keys.append(auto.keys[int(np.argmax(auto.bank@v))])
 idx=auto.index;top=art['ranked'][0][0]
 if len(set(keys))!=2 or any(idx.traits[k]['context_variable_or_progression'] for k in keys):return None
 a,b=keys;members=set(idx.traits[a]['canonically_associated_ids'])&set(idx.traits[b]['canonically_associated_ids'])
 pr=idx.prices.get(top)
 return pr if type(pr) is int and 1<=pr<=7 and {i for i in members if idx.prices.get(i)==pr}=={top} else None
class NativeShopRouter:
 def __init__(self,auto=None):
  self.auto=auto if auto is not None else AutoShop()
  self.low=LazyTransfer(self.auto)
 def close(self):self.auto.close()
 def high(self,im,all_prices):
  start=time.perf_counter_ns();geo=locate_fast(im);rows=[]
  for s in geo['slots']:
   art=self.auto.matcher.predict(im.crop(s['art']),self.auto.th);fused=art['canonical_id']
   required=expected_price(self.auto,art,im,s['icons']) if fused is None else None
   price=None
   if all_prices or required is not None:
    price=self.auto.ocr.price(im.crop(s['price']));status='attempted_read' if price is not None else 'attempted_abstain'
   else:status='not_attempted_identity_only'
   if required is not None and price==required:fused=art['ranked'][0][0]
   rows.append({'slot':s['slot'],'fused':fused,'canonical_id':None,'price':price,'price_status':status})
  return {'geometry':geo,'slots':rows,'total_ms':(time.perf_counter_ns()-start)/1e6}
 def run(self,path,expected_sha256,*,group_key,locator,all_prices=False,viewport=None,layout_hint='auto'):
  if not digest(expected_sha256) or not isinstance(group_key,str) or not group_key or not isinstance(locator,str) or not locator or type(all_prices) is not bool:raise ValueError('invalid source contract')
  if layout_hint not in ('auto','unsupported_windowed'):raise ValueError('unknown layout hint')
  data=Path(path).read_bytes()
  if sha(data)!=expected_sha256:raise ValueError('source SHA mismatch')
  im=Image.open(io.BytesIO(data)).convert('RGB');w,h=im.size
  if viewport is not None:
   # Non-full viewport is explicitly unsupported (no padding/cropping guess).
   roi(im,viewport)
  out={'schema_version':'tftleopard-shop-still/1.0','source_sha256':expected_sha256,'locator':locator,'group_key':group_key,'frame_size':[w,h],'coords':'source_xyxy_half_open_pixels','temporal_scope':'still_only','capture_patch':None,'reference_patch':'19.2','requested_price_policy':'all_prices' if all_prices else 'identity_only','source_viewport_xyxy_px':viewport,'shop_visibility':'unknown','ownership':None}
  if layout_hint=='unsupported_windowed' or (viewport is not None and list(viewport)!=[0,0,w,h]):
   return out|{'layout_status':'unsupported_windowed_viewport','slots':empty('not_attempted_unsupported_layout'),'warm_compute_ms':None}
  if (w,h) not in ((640,360),(1280,720)):
   return out|{'layout_status':'unsupported_native_size','slots':empty('not_attempted_unsupported_layout'),'warm_compute_ms':None}
  result=self.low.frame(im,all_prices=all_prices) if (w,h)==(640,360) else self.high(im,all_prices)
  geo=result['geometry']
  if geo['status']!='localized_profile_candidate':
   return out|{'layout_status':geo['status'],'slots':empty('not_attempted_unlocalized_layout'),'warm_compute_ms':result['total_ms']}
  raw={s['slot']:s for s in result['slots']};slots=[]
  for s in geo['slots']:
   i=s['slot'];r=raw[i];identity=r['fused'];pr=r['price'];status=r['price_status']
   if r['canonical_id'] is not None:raise ValueError('candidate engine attempted canonical ID assignment')
   if identity is not None and not isinstance(identity,str):raise ValueError('invalid candidate key')
   if status not in ('attempted_read','attempted_abstain','not_attempted_identity_only') or (status=='attempted_read')!=(type(pr) is int and 1<=pr<=7):raise ValueError('invalid price observation state')
   if status!='attempted_read' and pr is not None:raise ValueError('unknown price must be null')
   boxes=[s['art'],s['name'],s['price']]+s['icons'];whole=[min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)]
   ev={'slot':roi(im,whole),'art':roi(im,s['art']),'name_region':roi(im,s['name']),'price_region':roi(im,s['price']),'trait_regions':[roi(im,b)for b in s['icons']]}
   slots.append({'slot':i,'geometry':ev,'identity_status':'machine_candidate' if identity else 'unknown','identity_candidate':identity,'canonical_id':None,'price_status':status,'price_candidate':pr,'occupancy':'unknown'})
  return out|{'layout_status':'localized_profile_candidate','slots':slots,'warm_compute_ms':result['total_ms']}
def atlas_export(record,path,*,private=True):
 """Map to existing still-evidence sidecar, all claims stay machine-only unknown.
 Price candidates use hud.text_raw on a local shop-slot subject; never economy.gold.
 Validate exact source bytes and every ROI before exporting. No source bytes included.
 """
 raw=Path(path).read_bytes()
 if sha(raw)!=record['source_sha256']:raise ValueError('source changed since recognition')
 im=Image.open(io.BytesIO(raw)).convert('RGB')
 if list(im.size)!=record['frame_size'] or record['capture_patch'] is not None or record['temporal_scope']!='still_only' or record['ownership'] is not None:raise ValueError('invalid still-only record')
 if sorted(s['slot'] for s in record['slots'])!=list(range(5)):raise ValueError('expected five distinct local slots')
 for s in record['slots']:
  if s['canonical_id'] is not None or s['occupancy']!='unknown':raise ValueError('no accepted identity/occupancy')
  if s['geometry']:
   ev=s['geometry']
   for q in [ev['slot'],ev['art'],ev['name_region'],ev['price_region']]+ev['trait_regions']:
    if roi(im,q['bbox_xyxy_px'])!=q:raise ValueError('ROI hash changed')
 side=ROOT.parent/'still-evidence-atlas'
 if str(side) not in sys.path:sys.path.insert(0,str(side))
 from still_builder import Builder
 b=Builder(private=private,label='Offline shop source-local candidate evidence')
 s=b.still(sha=record['source_sha256'],locator=record['locator'],group_key=record['group_key'],width=im.width,height=im.height,viewport=record['source_viewport_xyxy_px'],verified=True,note='Static source only. No capture patch, owner or time verified. '+record['layout_status'])
 parent=b.subject(s,'screen','source screen')
 layout_context=b.evidence(s,'source_context',record['locator'],'Layout policy: '+record['layout_status']+'; no assumed slot region/visibility.')
 catalog=json.loads((ROOT/'catalog.json').read_text());patch=b.patch('19','19.2')
 _,entries=b.catalog(patch,sha((ROOT/'catalog.json').read_bytes()),'Set19.2 official reference metadata','local-reference-catalog',[{'canonical_key':r['canonical_id'],'display_name':r['display_name_en_US'],'kind':'unit'}for r in catalog['rows']])
 config=sha(json.dumps({'router':sha(Path(__file__).read_bytes()),'auto':sha((ROOT/'auto_shop_geometry.py').read_bytes()),'lazy':sha((ROOT/'lazy_shop_transfer.py').read_bytes()),'price_policy':record['requested_price_policy']},sort_keys=True).encode())
 run=b.run('tftLeopard-shop-source-evidence','1.0',config)
 for r in record['slots']:
  sub=b.subject(s,'shop_slot','proposed-slot-'+str(r['slot']),parent);geo=r['geometry'];evs={}
  if geo:
   for key,q in [('slot',geo['slot']),('art',geo['art']),('name_region',geo['name_region']),('price_region',geo['price_region'])]+[(f'trait-{i}',v)for i,v in enumerate(geo['trait_regions'])]:
    evs[key]=b.evidence(s,'visible_pixels',record['locator'],'Source pixels of candidate '+key+' region; visibility/occupancy not verified.',q['bbox_xyxy_px'],q['roi_sha256'],q['hash_basis'])
  idcand=r['identity_candidate'];price=r['price_candidate']
  if idcand is not None and (not geo or idcand not in entries or r['identity_status']!='machine_candidate'):raise ValueError('unmapped or unsupported machine identity candidate')
  if price is not None and (not geo or r['price_status']!='attempted_read' or not 1<=price<=7):raise ValueError('invalid machine price candidate')
  geom_c=[{'value':geo['slot']['bbox_xyxy_px'],'score_kind':'rank_only'}] if geo else []
  b.claim(s,sub,'geometry.shop_slot','machine_prediction','unknown','machine_only',run=run,note='Unconfirmed standard profile slot proposal; no occupancy or visible truth.',evidence=[evs['slot']] if geo else [layout_context],candidates=geom_c)
  candidates=[{'value':idcand,'catalog_entry_id':entries[idcand],'score_kind':'rank_only','note':'Unconfirmed candidate, 19.2 reference only.'}] if idcand is not None else []
  b.claim(s,sub,'shop.identity','machine_prediction','unknown','machine_only',run=run,note='Candidate only, not owned unit or board identity.',evidence=[evs[k] for k in evs if k!='name_region'] if geo else [layout_context],candidates=candidates)
  b.claim(s,sub,'slot.occupied','machine_prediction','unknown','machine_only',run=run,note='Occupancy not established; no empty inference.',evidence=[evs['slot']] if geo else [layout_context])
  b.claim(s,sub,'hud.text_raw','machine_prediction','unknown','machine_only',run=run,note='Shop price token only, not player gold. '+r['price_status'],evidence=[evs['price_region']] if geo else [layout_context],candidates=[{'value':str(price),'score_kind':'rank_only','note':'Unconfirmed complete digit token.'}] if price is not None else [])
 return b.finish()
