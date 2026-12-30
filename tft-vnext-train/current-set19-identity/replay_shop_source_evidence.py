"""Existing-source router/Atlas equivalence smoke; not a recognition benchmark."""
import json,collections
from PIL import Image
from shop_source_evidence import NativeShopRouter,atlas_export,ROOT,sha
from small_raster_transfer import Transfer
def main():
 base=ROOT.parent/'modern-global-acquisition/private'
 dev=json.loads((ROOT/'private/auto-shop-dev-grouped-manifest.json').read_text())['rows']
 prev=json.loads((base/'luna-twitch-janelle/PRIVATE-consensus-next5-shop.json').read_text())['rows']
 runner=NativeShopRouter();old_low=Transfer(runner.auto);metrics={}
 try:
  for label,rows in [('old_development_1280',dev),('already_scored_640',prev)]:
   c=collections.Counter()
   for j,s in enumerate(rows):
    p=base/s['file'];assert sha(p.read_bytes())==s['source_sha256'];im=Image.open(p).convert('RGB')
    before=old_low.frame(im) if im.size==(640,360) else runner.auto.frame(im);b={r['slot']:r for r in before['slots']}
    group='local-equivalence-group-'+str(j);loc='authorized-local-image-'+str(j)
    for all_prices in (False,True):
     record=runner.run(p,s['source_sha256'],group_key=group,locator=loc,all_prices=all_prices)
     assert record['layout_status']==before['geometry']['status'];c['exports']+=1
     for r in record['slots']:
      old=b.get(r['slot'],{})
      assert r['identity_candidate']==old.get('fused')
      if all_prices or r['price_status'] in ('attempted_read','attempted_abstain'):assert r['price_candidate']==old.get('price')
      else:assert r['price_candidate'] is None
      assert r['canonical_id'] is None and r['occupancy']=='unknown'
      c['slot_parity_checks']+=1;c['machine_name_candidates']+=int(r['identity_candidate'] is not None);c['price_attempted']+=int(r['price_status'] in ('attempted_read','attempted_abstain'));c['price_skipped_identity_only']+=int(r['price_status']=='not_attempted_identity_only')
      if r['geometry']:c['source_roi_hashes_verified']+=6
     release=atlas_export(record,p);assert all(q['status']=='unknown' and q['value'] is None for q in release['claims'])
     c['atlas_claims']+=len(release['claims']);c['atlas_rank_only_candidates']+=len(release['candidates'])
    c['source_stills']+=1
   metrics[label]=dict(c)
  s=prev[0];p=base/s['file'];r=runner.run(p,s['source_sha256'],group_key='windowed-test',locator='authorized-local-windowed-policy-test',viewport=[0,0,640,340]);assert r['layout_status']=='unsupported_windowed_viewport'
  assert all(q['identity_candidate'] is None and q['price_candidate'] is None for q in r['slots']);release=atlas_export(r,p);assert not release['candidates']
 finally:runner.close()
 result={'native_router_slices':metrics,'explicit_windowed_policy_smoke':True,'trusted_known_atlas_claims':0,'scope':'Prior-used dev 1280 and already-scored 640 static sources only, exact byte/ROI SHA verified and source-local Atlas validation. Parity with corresponding original engines, not new independent accuracy. Both price policies; candidate identity matches always, all-price exact prior price and attempted identity-only values match, skipped price null. Explicit windowed viewport test rejects unlocalized slots; no automatic viewport truth. No source rows or media exported.'}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-SHOP-SOURCE-EVIDENCE-SMOKE-AGGREGATE.json').open('x') as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
