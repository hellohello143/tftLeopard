"""Source-held genuine 1280 native preview adapter and Atlas diagnostic."""
import argparse,json,time,collections
from pathlib import Path
from PIL import Image
from shop_source_evidence import NativeShopRouter,atlas_export,ROOT,sha
from shop_evidence_cascade import normalize,pct
def run(manifest,base,excludes):
 frozen=ROOT/'SHOP-SOURCE-PROSPECTIVE-FREEZE.json';f=json.loads(frozen.read_text())
 for name,d in f['hashes'].items():assert sha((ROOT/name).read_bytes())==d,name
 seen={s['source_sha256'] for p in excludes for s in json.loads(p.read_text())['rows']}
 source=json.loads(manifest.read_text())['rows'];runner=NativeShopRouter();names=collections.defaultdict(set)
 for i,ls in json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'].items():
  for locale,n in ls.items():names[locale.replace('-','_'),normalize(n)].add(i)
 rows=[];frames=[];groups=set();times=collections.defaultdict(list);warm=collections.defaultdict(list);atlas_counts=collections.Counter();attempts=collections.Counter();unmapped=0
 try:
  for i,s in enumerate(source):
   p=(base/s['file']).resolve();assert base.resolve() in p.parents
   h=sha(p.read_bytes());assert h==s['source_sha256'] and h not in seen;seen.add(h)
   assert list(Image.open(p).size)==s['native_size']==[1280,720];assert sorted(q['slot'] for q in s['slots'])==list(range(5))
   groups.add(s['group']);out={}
   for flag in (bool(i%2),not bool(i%2)):
    k='all_prices' if flag else 'identity_only'
    # Only explicitly reviewed viewport information, not slot truth, enters router.
    t=time.perf_counter_ns();r=runner.run(p,h,group_key='private-creator-'+s['group'],locator='authorized-local-source-'+str(i),all_prices=flag,viewport=s.get('reviewed_viewport_xyxy_px'),layout_hint='unsupported_windowed' if s.get('reviewed_layout_kind')=='windowed' else 'auto')
    times[k].append((time.perf_counter_ns()-t)/1e6);out[k]=r
    if r['warm_compute_ms'] is not None:warm[k].append(r['warm_compute_ms'])
    ar=atlas_export(r,p);assert all(c['status']=='unknown' and c['value'] is None for c in ar['claims'])
    atlas_counts[k+'_claims']+=len(ar['claims']);atlas_counts[k+'_candidate_records']+=len(ar['candidates'])
   a=out['all_prices'];b=out['identity_only'];assert a['layout_status']==b['layout_status']
   for x,y in zip(a['slots'],b['slots']):
    assert x['slot']==y['slot'] and x['geometry']==y['geometry'] and x['identity_candidate']==y['identity_candidate']
    if y['price_status'] in ('attempted_read','attempted_abstain'):assert y['price_candidate']==x['price_candidate']
   preds={k:{r['slot']:r for r in v['slots']}for k,v in out.items()};frames.append(a['layout_status'])
   for q in s['slots']:
    truth=None
    if q.get('printed_name'):
     ids=names[s.get('locale','en_US').replace('-','_'),normalize(q['printed_name'])]
     if len(ids)==1:truth=next(iter(ids))
     else:unmapped+=1
    d={k:r[q['slot']]for k,r in preds.items()}
    for k,v in d.items():attempts[k]+=int(v['price_status'] in ('attempted_read','attempted_abstain'))
    rows.append((truth,q.get('printed_price'),q['visibility'],d))
 finally:runner.close()
 def stat(k,field,i):
  return {'correct':sum(r[i] is not None and r[3][k][field]==r[i] for r in rows),'wrong':sum(r[i] is not None and r[3][k][field] not in (None,r[i]) for r in rows),'withheld':sum(r[i] is not None and r[3][k][field] is None for r in rows),'empty_false':sum(r[2]=='visible_empty' and r[3][k][field] is not None for r in rows),'unscorable_nonempty_candidates':sum(r[i] is None and r[2]!='visible_empty' and r[3][k][field] is not None for r in rows)}
 metrics={}
 for k in ('identity_only','all_prices'):
  metrics[k]={'identity':stat(k,'identity_candidate',0),'price':stat(k,'price_candidate',1),'price_slot_attempts':attempts[k],'warm_engine_p95_ms':pct(warm[k],95),'full_source_adapter_p95_ms':pct(times[k],95)}
 return {'source_manifest_sha256':sha(manifest.read_bytes()),'freeze_sha256':sha(frozen.read_bytes()),'excluded_manifest_sha256s':[sha(p.read_bytes()) for p in excludes],'native_size':[1280,720],'source_stills':len(source),'conservative_creator_groups':len(groups),'source_slot_opportunities':len(rows),'known_named':sum(r[0] is not None for r in rows),'known_price':sum(r[1] is not None for r in rows),'visible_empty':sum(r[2]=='visible_empty' for r in rows),'hidden_or_unscorable_other':sum(r[0] is None and r[2]!='visible_empty' for r in rows),'unmapped_frozen_names':unmapped,'layout_candidates':sum(k=='localized_profile_candidate' for k in frames),'layout_status_counts':dict(collections.Counter(frames)),'mode_geometry_and_identity_parity':True,'atlas_validated_counts':dict(atlas_counts),'metrics':metrics,'trusted_known_claims':0,'scope':'Prospective independent new 1280×720 linked original static previews, not same-source upgrades, publisher/capture context not exact game proof. Two reviewer truth, exact digest and ROI verification; unsupported windowed viewport policy if explicitly known. Locale-exact printed aliases, unknown labels not guessed. Candidate agreement only, no trusted identity/price/occupancy/timeline. Small source sample; warm engine excludes decode/initialization, full source adapter includes source loading/hash/ROI evidence but not Atlas export. Explicit price skipped withheld, no false empty inference. No per-source rows exported.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--exclude-manifest',type=Path,action='append',required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args();o=run(a.manifest,a.base,a.exclude_manifest);print(json.dumps(o,indent=2))
 with a.aggregate.open('x') as f:json.dump(o,f,indent=2)
