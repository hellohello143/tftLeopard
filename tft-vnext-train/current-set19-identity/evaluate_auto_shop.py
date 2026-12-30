"""Frozen retrospective standard-layout shop benchmark. No identity promotion.

Private source-review manifest supplies ONLY evaluation truth; source-local
geometry, price, art and icon candidates are derived automatically from native
pixels. These are review candidates, not board/bench observations.
"""
import argparse,json,time,collections,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from auto_shop_geometry import locate,PriceOCR
from trait_shop_fusion import TraitIndex,ROOT,sha,normalize,pct,ReferenceMatcher
from trait_icon_diagnostic import descriptor,query
FROZEN='172c326b864aaaba81e7e32331eb01d482e3c23bd8dbbabad46641de0ae30aa6'
class AutoShop:
 def __init__(self):
  assert sha((ROOT/'auto_shop_geometry.py').read_bytes())==FROZEN
  self.index=TraitIndex();self.ocr=PriceOCR()
  catalog=json.loads((ROOT/'catalog.json').read_text());self.matcher=ReferenceMatcher(catalog,ROOT/'private')
  self.th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
  self.names=collections.defaultdict(set)
  for ident,ls in json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'].items():
   for locale,v in ls.items():self.names[locale,normalize(v)].add(ident)
  a=ROOT/'private/riot-trait-icons';rr=json.loads((a/'manifest.json').read_text());ids={r['official_trait_id']:r['trait_key'] for r in self.index.rows}
  bank=[];self.keys=[]
  for r in rr:
   p=a/r['file'];assert sha(p.read_bytes())==r['sha256']
   v=descriptor(np.asarray(Image.open(p).convert('RGBA'),dtype=np.float32)[:,:,3]/255)
   if v is not None and r['official_id'] in ids:bank.append(v);self.keys.append(ids[r['official_id']])
  self.bank=np.stack(bank)
 def close(self):self.ocr.close()
 def frame(self,im):
  t=time.perf_counter_ns();geo=locate(im);tg=time.perf_counter_ns();out=[]
  for s in geo['slots']:
   start=time.perf_counter_ns();art=self.matcher.predict(im.crop(s['art']),self.th);base=art['canonical_id']
   ta=time.perf_counter_ns()
   # Price independently read on all localized slots for diagnostic. For
   # production speed can skip when frozen art confidently ranks; not here.
   pr=self.ocr.price(im.crop(s['price']));tp=time.perf_counter_ns()
   fused=base;traits=[]
   if base is None and pr is not None:
    for bb in s['icons']:
     v=query(im.crop(bb))
     if v is not None:traits.append(self.keys[int(np.argmax(self.bank@v))])
    if len(set(traits))==2 and all(not self.index.traits[k]['context_variable_or_progression'] for k in traits):
     k1,k2=traits;poss={i for i in set(self.index.traits[k1]['canonically_associated_ids'])&set(self.index.traits[k2]['canonically_associated_ids']) if self.index.prices.get(i)==pr}
     if poss=={art['ranked'][0][0]}:fused=next(iter(poss))
   end=time.perf_counter_ns()
   out.append({'slot':s['slot'],'art':base,'fused':fused,'price':pr,'art_ms':(ta-start)/1e6,'price_ms':(tp-ta)/1e6,'total_ms':(end-start)/1e6,'traits_ranked':traits,'geometry_candidate':True})
  return {'geometry':geo,'slots':out,'geometry_ms':(tg-t)/1e6,'total_ms':(time.perf_counter_ns()-t)/1e6}
def score(manifest,base):
 data=json.loads(manifest.read_text());m=AutoShop();by=collections.defaultdict(list);fr=collections.defaultdict(list);unmapped=0
 seen=set()
 try:
  for s in data['rows']:
   p=(base/s['file']).resolve();assert base.resolve() in p.parents
   assert sha(p.read_bytes())==s['source_sha256'] and s['source_sha256'] not in seen;seen.add(s['source_sha256'])
   assert sorted(a['slot'] for a in s['slots'])==list(range(5))
   assert all(a['visibility'] in ('visible_named','visible_occupied','visible_empty','unknown','hidden') for a in s['slots'])
   assert all((a.get('printed_name') is None and a.get('printed_price') is None) if a['visibility'] in ('visible_empty','hidden') else True for a in s['slots'])
   im=Image.open(p).convert('RGB');assert list(im.size)==s['native_size']
   r=m.frame(im);group=str(im.width)+'x'+str(im.height)
   fr[group].append((s['group'],s['visibility'],r['geometry']['status'],r['geometry_ms'],r['total_ms']))
   predictions={x['slot']:x for x in r['slots']};assert len(s['slots'])==5
   for a in s['slots']:
    v=predictions.get(a['slot'],{'art':None,'fused':None,'price':None,'geometry_candidate':False})
    truth=None
    if a.get('printed_name'):
     ids=m.names[s.get('locale','en_US'),normalize(a['printed_name'])]
     if len(ids)==1:truth=next(iter(ids))
     else:unmapped+=1
    by[group].append((a['visibility'],truth,a.get('printed_price'),v,s['group']))
 finally:m.close()
 reports={}
 for g,rows in by.items():
  known=sum(t is not None for _,t,_,_,_ in rows);empty=sum(vis=='visible_empty' for vis,*_ in rows);price_n=sum(pr is not None for _,_,pr,_,_ in rows)
  frames=fr[g];r={'frames':len(frames),'conservative_source_groups':len(set(x[0] for x in frames)),'visible_shop_frames':sum(x[1]=='visible_shop' for x in frames),'layout_candidates':sum(x[2]=='localized_profile_candidate' for x in frames),'visible_shop_layout_candidates':sum(x[1]=='visible_shop' and x[2]=='localized_profile_candidate' for x in frames),'nonvisible_or_unclear_layout_candidates':sum(x[1]!='visible_shop' and x[2]=='localized_profile_candidate' for x in frames),'slot_opportunities':len(rows),'known_named':known,'visible_empty':empty,'name_unscorable_nonempty_or_unknown':len(rows)-known-empty,'known_price':price_n,
      'price':{'correct':sum(pr is not None and v['price']==pr for _,_,pr,v,_ in rows),'wrong':sum(pr is not None and v['price'] not in (None,pr) for _,_,pr,v,_ in rows),'withheld':sum(pr is not None and v['price'] is None for _,_,pr,v,_ in rows),'empty_false':sum(vis=='visible_empty' and v['price'] is not None for vis,_,_,v,_ in rows),'unscorable_nonempty_or_unknown_candidates':sum(vis!='visible_empty' and pr is None and v['price'] is not None for vis,_,pr,v,_ in rows)},
      'warm_frame_geometry_p95_ms':pct([x[3] for x in frames],95),'warm_frame_all_five_price_and_art_p95_ms':pct([x[4] for x in frames],95)}
  for mode in ('art','fused'):
   r[mode]={'correct':sum(t is not None and v[mode]==t for _,t,_,v,_ in rows),'wrong':sum(t is not None and v[mode] not in (None,t) for _,t,_,v,_ in rows),'withheld_named':sum(t is not None and v[mode] is None for _,t,_,v,_ in rows),'empty_false':sum(vis=='visible_empty' and v[mode] is not None for vis,_,_,v,_ in rows),'unscorable_nonempty_or_unknown_candidates':sum(vis!='visible_empty' and t is None and v[mode] is not None for vis,t,_,v,_ in rows)}
  reports[g]=r
 return {'manifest_sha256':sha(manifest.read_bytes()),'source_protocol_sha256':sha((ROOT/'AUTO-SHOP-LOCALIZATION-FREEZE.json').read_bytes()),'auto_geometry_sha256':FROZEN,'unmapped_frozen_names':unmapped,'native_strata':reports,'scope':'Source-bound reviewed static thumbnails. Exact 19.2 capture builds and match IDs unverified; no PTS. Readable printed names and price only; unknowns remain unscorable, candidate counts separate. Layout, art, complete-token OCR and icons are automatic native-coordinate crop proposals. Candidate agreement only, no trusted new identities or observed ownership. Warm CPU excludes image decode, initialization and human truth. No full-frame resolution enlargement. No source images or individual predictions exported.','trusted_identity_assignments':0}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args()
 out=score(a.manifest,a.base);print(json.dumps(out,indent=2))
 with a.aggregate.open('x') as f:json.dump(out,f,indent=2)
