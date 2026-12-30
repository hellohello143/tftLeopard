"""Equivalence replay only on the already-scored prospective eight sources."""
import json,time,collections
from pathlib import Path
from PIL import Image
from evaluate_auto_shop import AutoShop,ROOT,sha,pct
from small_raster_transfer import Transfer
from lazy_shop_transfer import LazyTransfer
def main():
 base=ROOT.parent/'modern-global-acquisition/private'
 manifest=base/'luna-twitch-shoma/PRIVATE-consensus-next8-shop.json'
 assert sha(manifest.read_bytes())=='dda70c96c529a5a2aa7cd05e6731c1a425825cece9387dea7d741caed6b265e0'
 assert sha((ROOT/'small_raster_transfer.py').read_bytes())=='05a85b113c3f9d287df37dcb06660aee507df1ad16f6bc60f1bf64d658b8426e'
 assert sha((ROOT/'lazy_shop_transfer.py').read_bytes())=='e7c69bb2020c5e5ac1313eaa929fef599f1043c285a0c42287b022cad4eedb9f'
 assert sha((ROOT/'fast_shop_geometry.py').read_bytes())=='5109d9fbd2210d9bcd7c358b124f7781db2f0b6db974b49698698dc2b827657c'
 m=AutoShop();a=Transfer(m);b=LazyTransfer(m);frames=[];totals=collections.Counter();timing=collections.defaultdict(list);visible_timing=collections.defaultdict(list)
 def call(i,im):return a.frame(im) if i==0 else b.frame(im,all_prices=(i==2))
 def check(aa,bb,cc,labels,count=False):
  assert aa['geometry']==bb['geometry']==cc['geometry'],'geometry optimizer changed result'
  arows={o['slot']:o for o in aa['slots']};brows={o['slot']:o for o in bb['slots']};crows={o['slot']:o for o in cc['slots']}
  assert arows.keys()==brows.keys()==crows.keys()
  for i in arows:
   x,y,z=arows[i],brows[i],crows[i]
   for k in ('art_upper','fused','canonical_id'):assert x[k]==y[k]==z[k],(i,k)
   assert x['price']==z['price']
   if y['price_status']!='not_attempted_identity_only':assert y['price']==x['price']
   else:assert y['price'] is None
   if count:
    totals['localized_slots']+=1;totals['identity_price_attempts']+=int(y['price_status']!='not_attempted_identity_only');totals['all_price_attempts']+=1
  if count:
   for l in labels:
    i=l['slot'];price=l['printed_price']
    if price is not None:
     totals['known_price']+=1
     for tag,rows in [('original',arows),('identity_only',brows),('all_prices',crows)]:
      v=rows.get(i,{}).get('price');totals[tag+'_price_correct']+=int(v==price);totals[tag+'_price_wrong']+=int(v not in (None,price));totals[tag+'_price_withheld']+=int(v is None)
 try:
  for s in json.loads(manifest.read_text())['rows']:
   p=(base/s['file']).resolve();assert base.resolve() in p.parents and sha(p.read_bytes())==s['source_sha256'];im=Image.open(p).convert('RGB');assert im.size==(640,360)
   frames.append((im,s['slots'],s['visibility']))
   check(call(0,im),call(1,im),call(2,im),s['slots'],count=True)
  # Rotate fixed order across repeats to avoid systematic warm-cache bias.
  for repeat in range(5):
   for j,(im,labels,visibility) in enumerate(frames):
    outputs={}
    for i in [(repeat+j+k)%3 for k in range(3)]:
     t=time.perf_counter_ns();out=call(i,im);ms=(time.perf_counter_ns()-t)/1e6;outputs[i]=out;timing[i].append(ms)
     if visibility=='visible_shop':visible_timing[i].append(ms)
    check(outputs[0],outputs[1],outputs[2],labels)
 finally:m.close()
 report={'source_manifest_sha256':sha(manifest.read_bytes()),'scope':'Equivalence replay of eight already scored native sources ONLY. No novel accuracy estimate or thresholds changed. Both lazy modes exact prior candidate and geometry equality every frame/repeat. All-prices exact prior price equality. Identity-only mode intentionally omits some price observations; skipped is not empty. Warm process CPU, includes all attempted stage costs, excludes image decode/init. No novel heldout opened.','repetitions':5,'frames':len(frames),'logical_equivalence_assertions_passed':True,'counts':dict(totals),'timing':{}}
 for i,k in enumerate(('original','identity_only','all_prices')):
  report['timing'][k]={'all_frames_p50_ms':pct(timing[i],50),'all_frames_p95_ms':pct(timing[i],95),'visible_shop_p50_ms':pct(visible_timing[i],50),'visible_shop_p95_ms':pct(visible_timing[i],95),'samples':len(timing[i])}
 print(json.dumps(report,indent=2))
 with (ROOT/'PUBLIC-LAZY-SHOP-EQUIVALENCE-AGGREGATE.json').open('x') as f:json.dump(report,f,indent=2)
if __name__=='__main__':main()
