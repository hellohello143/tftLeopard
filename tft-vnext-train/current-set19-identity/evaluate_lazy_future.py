"""Independent source-held lazy shopper check, all visibility states retained."""
import argparse,json,time,collections
from pathlib import Path
from PIL import Image
from evaluate_auto_shop import AutoShop,ROOT,sha,normalize,pct
from small_raster_transfer import Transfer
from lazy_shop_transfer import LazyTransfer
def run(manifest,base,excludes):
 assert sha((ROOT/'LAZY-SHOP-TRANSFER-FREEZE.json').read_bytes())=='35b8a083672b0e1561f8554c03f8451360b7b34ea1ecd7851684cfb7e3786694'
 assert sha((ROOT/'lazy_shop_transfer.py').read_bytes())=='e7c69bb2020c5e5ac1313eaa929fef599f1043c285a0c42287b022cad4eedb9f'
 assert sha((ROOT/'fast_shop_geometry.py').read_bytes())=='5109d9fbd2210d9bcd7c358b124f7781db2f0b6db974b49698698dc2b827657c'
 seen={s['source_sha256'] for p in excludes for s in json.loads(p.read_text())['rows']}
 m=AutoShop();prior=Transfer(m);lazy=LazyTransfer(m);rows=[];frames=[];groups=set();times=collections.defaultdict(list);attempts=collections.Counter()
 policies=['baseline','adapted','lazy_identity_only','lazy_all_prices']
 try:
  for j,s in enumerate(json.loads(manifest.read_text())['rows']):
   path=(base/s['file']).resolve();assert base.resolve() in path.parents
   h=sha(path.read_bytes());assert h==s['source_sha256'] and h not in seen;seen.add(h)
   im=Image.open(path).convert('RGB');assert im.size==(640,360) and list(im.size)==s['native_size']
   assert sorted(q['slot'] for q in s['slots'])==list(range(5));groups.add(s['group'])
   calls=[lambda:m.frame(im),lambda:prior.frame(im),lambda:lazy.frame(im),lambda:lazy.frame(im,all_prices=True)]
   result={}
   for i in [(j+k)%len(policies) for k in range(len(policies))]:
    t=time.perf_counter_ns();result[policies[i]]=calls[i]();times[policies[i]].append((time.perf_counter_ns()-t)/1e6)
   a,b,c=[result[k] for k in policies[1:]]
   assert a['geometry']==b['geometry']==c['geometry']
   d={k:{r['slot']:r for r in o['slots']} for k,o in result.items()}
   assert d['adapted'].keys()==d['lazy_identity_only'].keys()==d['lazy_all_prices'].keys()
   for i in d['adapted']:
    a,b,c=[d[k][i] for k in policies[1:]]
    for key in ('art_upper','fused','canonical_id'):assert a[key]==b[key]==c[key]
    assert a['price']==c['price']
    if b['price_status']!='not_attempted_identity_only':assert a['price']==b['price']
   for k in policies:
    attempts[k]+=sum(r.get('price_status')!='not_attempted_identity_only' for r in d[k].values())
   frames.append({k:result[k]['geometry']['status'] for k in policies})
   for q in s['slots']:
    truth=None
    if q.get('printed_name'):
     n=m.names[s.get('locale','en_US'),normalize(q['printed_name'])]
     if len(n)==1:truth=next(iter(n))
    rows.append((truth,q.get('printed_price'),q['visibility'],{k:d[k].get(q['slot'],{}) for k in policies}))
 finally:m.close()
 def stat(k,p,i):
  return {'correct':sum(r[i] is not None and r[3][k].get(p)==r[i] for r in rows),'wrong':sum(r[i] is not None and r[3][k].get(p) not in (None,r[i]) for r in rows),'withheld':sum(r[i] is not None and r[3][k].get(p) is None for r in rows),'empty_false':sum(r[2]=='visible_empty' and r[3][k].get(p) is not None for r in rows),'unscorable_nonempty_candidates':sum(r[i] is None and r[2]!='visible_empty' and r[3][k].get(p) is not None for r in rows)}
 out={k:{'identity':stat(k,'fused',0),'price':stat(k,'price',1),'layout_candidates':sum(r[k]=='localized_profile_candidate' for r in frames),'price_slot_attempts':attempts[k],'warm_frame_p95_ms':pct(times[k],95)} for k in policies}
 return {'source_manifest_sha256':sha(manifest.read_bytes()),'exclusion_manifest_sha256s':[sha(p.read_bytes()) for p in excludes],'native_size':[640,360],'source_stills':len(frames),'conservative_source_groups':len(groups),'slots':len(rows),'known_named':sum(r[0] is not None for r in rows),'known_price':sum(r[1] is not None for r in rows),'true_empty':sum(r[2]=='visible_empty' for r in rows),'other_unscorable':sum(r[0] is None and r[2]!='visible_empty' for r in rows),'geometry_identity_and_all_price_parity':True,'results':out,'scope':'Independent unscored source-only static native 640×360; all prior source SHA rows excluded. Candidate agreement only, no trusted identity, occupancy or verified patch. Explicit lazy identity-only skipped price observations are withheld, not inferred empties. Frame timing excludes init/image loading, no repeated scores or threshold tuning. Small sample and correlated creator sources. No row data exported.','trusted_identity_assignments':0}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--exclude-manifest',type=Path,action='append',required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args();o=run(a.manifest,a.base,a.exclude_manifest);print(json.dumps(o,indent=2))
 with a.aggregate.open('x') as f:json.dump(o,f,indent=2)
