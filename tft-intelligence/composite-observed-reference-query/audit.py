"""Actual typed composite checks; no timing, media, predictions or private rows in aggregate."""
import argparse,collections,json,hashlib,sys
from pathlib import Path
from planner import batch,dependencies,canon,digest,private_write,reference_coverage,require,HERE,ROOT,CTX
SHA_A='2e98e6661e669ea44799aa369a53a091769ed14628797b82b4030cdf5261fac4'
SHA_B='7dd8d6ac32ef346aed054dae1a2fa7248b23c9a0a3074e924041d5bc8b9ee24c'
SHA_C='a796a79fb8234ee5eb31c7353e814f9959b56414307c8d54b363bfd9190d1ede'
DB_SHA='a625f60627412bcc529161203219f6982ca5f672b996aecec4d0dabe718c90a0'
def ref(v='16.24.1',locale='en_US'):
 return {'version':v,'locale':locale,'kind':'champion','filters':{'cost':3}}
def request(id,kind,**kw):return {'id':id,'kind':kind,**kw}
def questions():
 return [request('offer_a1','offer',source_sha256=SHA_A,slot_index=1),
  request('compare_a1','compare_offer_reference',source_sha256=SHA_A,slot_index=1,reference=ref()),
  request('completeness_a','source_completeness',source_sha256=SHA_A),
  request('empty_b3','offer',source_sha256=SHA_B,slot_index=3),
  request('completeness_b','source_completeness',source_sha256=SHA_B),
  request('cropped_index','offer',source_sha256=SHA_C,slot_index=1),
  request('completeness_c','source_completeness',source_sha256=SHA_C),
  request('absent_version','reference_coverage',reference=ref('16.24.2')),
  request('same_reference','reference_coverage',reference=ref()),
  request('as_of_live','as_of_current',source_sha256=SHA_A),
  request('absent_source','offer',source_sha256='0'*64,slot_index=1),
  request('older_reference','reference_coverage',reference=ref('14.24.1')),
  request('compare_empty','compare_offer_reference',source_sha256=SHA_B,slot_index=3,reference=ref()),
  request('unsupported_locale','reference_coverage',reference=ref(locale='ko_KR'))]
def summary(result,r):
 d={'status':r['status'],'claim_refs':len(r['claim_refs'])}
 if 'slot' in r:
  f=r['slot']['fields'];d.update(occupancy=f['slot.occupied']['value'],name_known=f['printed-name']['status']=='known',price_known=f['printed-price']['status']=='known',canonical_known=f['shop.identity']['status']=='known')
 if 'slots' in r:
  slots=r['slots'];n=sum(s['absolute_slot_index'] is not None for s in slots);occ=[s['fields']['slot.occupied']['value'] for s in slots]
  d.update(indexed=n,unindexed=len(slots)-n,unreviewed=len(r['absolute_slots_without_indexed_review']),occupied=sum(v is True for v in occ),empty=sum(v is False for v in occ),unknown=sum(v is None for v in occ))
 if 'reference_key' in r:
  v=result['reference_catalog'][r['reference_key']];d.update(ref_status=v['status'],ref_matches=v['matching_definitions'],ref_unresolved=v['unresolved_definitions'])
 if 'join_status' in r:d['join_status']=r['join_status']
 return d
def evaluate(db,catalog,priv):
 require(digest(HERE/'PLAN.md')=='b00438cef1e3d1657cfbc6d36d351da2afc770d669902725b60c7d8729cc0b11','plan pin changed')
 require(digest(HERE/'EXPECTED.json')=='1aaae234b522bb2c73c2899467be246df0eaac2375ca27715b14f056f5094939','expectation pin changed')
 require(digest(catalog)=='514c88b6a26a85d62d5ad9a1eafaac86b8e500fa8db48a0fa8330a1dee69f9db','benchmark local catalog changed')
 expected=json.loads((HERE/'EXPECTED.json').read_text());qs=questions();result=batch(qs,db,DB_SHA,catalog,private_local=True)
 got={r['id']:summary(result,r) for r in result['questions']}
 require(canon(got)==canon(expected['questions']),'typed composite result differs from predeclared expectation')
 q={r['id']:r for r in result['questions']};counts=result['read_counts']
 for k,v in [('claim_evidence_reads','expected_unique_claim_reads'),('claim_reference_uses','expected_claim_reference_uses'),('reused_claim_reads','expected_reused_claim_reads'),('static_reference_calls','expected_static_reference_calls'),('static_reference_uses','expected_static_reference_uses'),('reused_reference_uses','expected_reused_reference_uses'),('unsupported_reference_not_run','expected_unsupported_reference_not_run')]:
  require(counts[k]==expected[v],'dedup/read-count invariant failed '+k)
 # Actual exact direct Atlas evidence and snapshot parity, independently materialized outside planner counts.
 ctxmod,static=dependencies();sys.path.insert(0,str(CTX.parents[1]))
 from snapshot import read_db,evidence,snapshot
 d=read_db(db,private=True);full_payload=0;contributors=0
 for k,v in result['evidence_catalog'].items():
  assert canon(v)==canon(evidence(d,k));full_payload+=1;contributors+=len(v['evidence'])
 for r in (q['completeness_a'],q['completeness_b'],q['completeness_c']):
  src=snapshot(d,r['source_sha256'])
  assert canon(r['slots'])==canon(src['reviewed_slot_records']) and r['absolute_slots_without_indexed_review']==src['absolute_slots_without_indexed_review']
 for key in ('compare_a1','compare_empty'):
  assert q[key]['observed_reference_identity'] is None and q[key]['observed_reference_price_match'] is None
 direct_refs={}
 for question in qs:
  if 'reference' not in question:continue
  args=question['reference'];refkey=hashlib.sha256(canon(args).encode()).hexdigest()
  if refkey in direct_refs:continue
  direct_refs[refkey]=reference_coverage(static,args,catalog)
  assert canon(direct_refs[refkey])==canon(result['reference_catalog'][refkey])
 require(full_payload==contributors==78 and len(direct_refs)==4,'direct parity denominator mismatch')
 private_write(priv/'composite-private-result.json',result)
 return {'scope':'Fourteen predeclared exact composite questions, existing same Wave3 private reviewed metadata plus pinned static reference coverage. No media or model inference, no new identity or gameplay claim. Actual read dedup within one verified context; full direct parity verification separately counted, not timing.','questions':len(qs),'exact_typed_answers':len(got),'direct_full_claim_payloads_exact':full_payload,'direct_evidence_contributors_exact':contributors,'direct_full_source_snapshot_parity':3,'direct_reference_payloads_exact':len(direct_refs),'read_counts':counts,'unknown_or_refused_current_or_index_or_source':sum(r['status'].startswith(('unknown','refused')) for r in q.values()),'observed_to_reference_joins_refused':sum(r.get('join_status')=='unknown_no_verified_observation_reference_bridge' for r in q.values()),'unsupported_exact_reference_locale_not_run':counts['unsupported_reference_not_run'],'verified_current_gameplay':False,'machine_facts_promoted':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('db',type=Path);p.add_argument('catalog',type=Path);p.add_argument('private_dir',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 if a.out.exists():raise SystemExit('no overwrite')
 d=evaluate(a.db,a.catalog,a.private_dir)
 with a.out.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
 print(json.dumps(d,indent=2))
