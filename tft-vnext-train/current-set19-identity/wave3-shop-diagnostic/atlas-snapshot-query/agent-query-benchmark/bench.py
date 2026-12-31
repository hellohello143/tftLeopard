"""Exact typed query benchmark on private authorized Atlas metadata/public aggregate index; no media."""
import argparse,collections,copy,hashlib,importlib.util,json,math,statistics,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
REG=ROOT/'tft-intelligence/benchmark-result-registry-extension'
sys.path.insert(0,str(HERE.parent))
from snapshot import snapshot,read_db,validate,evidence,counters,ident
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p,w):
 if h(p)!=w:raise ValueError('query input pin mismatch '+p.name)
SOURCES=(
 '2e98e6661e669ea44799aa369a53a091769ed14628797b82b4030cdf5261fac4',
 '7dd8d6ac32ef346aed054dae1a2fa7248b23c9a0a3074e924041d5bc8b9ee24c',
 'a796a79fb8234ee5eb31c7353e814f9959b56414307c8d54b363bfd9190d1ede')
def load_registry_module():
 for n,d in [('extension.py','b2c40c2eefd3041ba3d04ad6ee74b1d7755393e189ffdffa541f18f9721a92d1'),('PINNED-AGGREGATES.json','23f0b359826dd3d1bf41ad8b8db1ef041f154b9177bcc79714b86b798404d1ef'),('PUBLIC-FILES.json','e1ab41170642dec6f43fae2cfb57b98f0dafa6c7f407da1e08d9aa6a4c103727')]:pin(REG/n,d)
 spec=importlib.util.spec_from_file_location('registry_extension_benchmark',REG/'extension.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e);return e
def index_info(q,include_unindexed=False):
 v=q['reviewed_slot_records']
 d={'indexed':sorted(r['absolute_slot_index'] for r in v if r['absolute_slot_index'] is not None),'unreviewed':q['absolute_slots_without_indexed_review']}
 if include_unindexed:d['unindexed']=sum(r['absolute_slot_index'] is None for r in v)
 return d
def occupancy(q):
 c=collections.Counter()
 for r in q['reviewed_slot_records']:
  v=r['fields']['slot.occupied'];k='unknown' if v['status']!='known' else 'occupied' if v['value'] is True else 'empty'
  c[k]+=1
 return {k:c[k] for k in ('occupied','empty','unknown')}
def literals(q):
 rows=q['reviewed_slot_records']
 return {'name_literals':sum(r['fields']['printed-name']['status']=='known' for r in rows),'price_literals':sum(r['fields']['printed-price']['status']=='known' for r in rows),'canonical_unknown':sum(r['fields']['shop.identity']['status']=='unknown' for r in rows)}
def reject(call):
 try:call()
 except ValueError:return True
 return False
def metrics(v):
 if not v:raise ValueError('no query timings')
 return {'calls':len(v),'p50_ms':round(statistics.median(v),4),'p95_nearest_rank_ms':round(sorted(v)[math.ceil(.95*len(v))-1],4),'max_ms':round(max(v),4)}
def suite(db,e):
 def dbread():return read_db(db,private=True)
 def qs(i):return snapshot(dbread(),SOURCES[i])
 def all_slots(d):return [slot for h0 in SOURCES for slot in snapshot(d,h0)['reviewed_slot_records']]
 def q10():
  d=dbread();rows=all_slots(d);v=[r['fields']['shop.identity'] for r in rows];prices=[r['fields']['printed-price'] for r in rows]
  assert all(isinstance(x['value'],str) for x in prices if x['status']=='known')
  return {'slot_records':len(rows),'canonical_known':sum(x['status']=='known' for x in v),'canonical_unknown':sum(x['status']=='unknown' for x in v),'raw_price_literals':sum(x['status']=='known' for x in prices),'known_machine_facts':counters(d)['known_machine_facts']}
 def q11():
  d=dbread();n=0;support=collections.Counter();mismatch=0;seen=set()
  for sh in SOURCES:
   q=snapshot(d,sh)
   for row in q['reviewed_slot_records']:
    for f in row['fields'].values():
     claim=f['claim_id'];assert claim not in seen;seen.add(claim)
     ev=evidence(d,claim);n+=1
     assert ev['claim']['status']==f['status'] and ev['claim']['value']==f['value']
     mismatch+=int(ev['source']['sha256']!=sh or ev['subject']['still_id']!=ev['still']['id'])
     for r in ev['evidence']:support[r['kind']]+=1;mismatch+=int(r['still_id']!=ev['still']['id'] or r['source_id']!=ev['source']['id'])
  return {'claims':n,'evidence_contributors':sum(support.values()),'visible_pixel_contributors':support['visible_pixels'],'review_note_contributors':support['review_note'],'cross_source_mismatches':mismatch}
 def q13():
  d=dbread();clone=copy.deepcopy(d);dup=copy.deepcopy(clone['stills'][0]);dup['id']=ident('still','generated-duplicate-test');dup['group_id']=clone['stills'][1]['group_id'];clone['stills'].append(dup)
  # Different group on same source hash is invalid, not silently merged.
  try:validate(clone)
  except ValueError:return {'duplicate_source_rejected':True}
  return {'duplicate_source_rejected':False}
 def q14():
  d=dbread();s=d['stills'];return {'source_stills':len(s),'capture_date_unknown':sum(x['capture_status']=='unknown' and x['capture_date_start'] is None and x['capture_date_end'] is None for x in s),'capture_patch_unknown':sum(x['patch_status']=='unknown' and x['patch_id'] is None for x in s),'listing_recency_only':sum(x['publication_status']=='listing_recency_only' for x in s),'still_only':sum(x['temporal_scope']=='still_only' for x in s),'own_player_gold_claims':sum(c['field']=='economy.gold' for c in d['claims']),'board_identity_claims':sum(c['field']=='unit.identity' for c in d['claims'])}
 def reg():
  return e.make(ROOT,e.prior.parse((REG/'PINNED-AGGREGATES.json').read_bytes()))
 def q15():
  rows=reg();return {'total':len(rows),**{k:len(e.select(rows,k)) for k in ('real_rendered_dev','synthetic','historical','retained_diagnostic')},'actual_current_live':len(e.select(rows,'current_live')),'qualified':len(e.select(rows,qualification=True))}
 def q16():
  r,=e.select(reg(),id='editorial_shop_names_prices');a=r['arms'];s=a['reviewed_card_single_art_and_price'];t=s['counts'];v=a['resized_fused']['counts']
  return {'native_unsupported_frames':a['native_default']['layout']['unsupported_native_size'],'full_frame_name_exact':v['name_exact'],'full_frame_price_exact':v['price_exact'],'assisted_names_exact':t['name_exact'],'assisted_prices_exact':t['price_exact'],'assisted_name_denominator':t['name_opportunities'],'assisted_price_denominator':t['price_opportunities'],'assisted_role_explicit':s['role']=='reviewed_card_geometry_assisted'}
 def q17():
  r,=e.select(reg(),id='rendered_shop_rail_transfer_rejected');a=r['arms'];v=a['frozen_rail_gate']
  return {'reviewed_boxes':v['indexed_box_denominator'],'matched_boxes':v['matched_iou_ge_0_5'],'native_unsupported_frames':a['original_native_router']['unsupported_frames'],'qualification':r['qualified']}
 def q18():
  rows=reg();return {'missing_id_records':len(e.select(rows,id='no-such-query-result')),'qualified_records':len(e.select(rows,qualification=True)),'current_live_records':len(e.select(rows,'current_live'))}
 return {
  'q01':('atlas_snapshot',lambda:index_info(qs(0))),
  'q02':('atlas_snapshot',lambda:occupancy(qs(0))),
  'q03':('atlas_snapshot',lambda:literals(qs(0))),
  'q04':('atlas_snapshot',lambda:index_info(qs(1))),
  'q05':('atlas_snapshot',lambda:occupancy(qs(1))),
  'q06':('atlas_snapshot',lambda:literals(qs(1))),
  'q07':('atlas_snapshot',lambda:index_info(qs(2),True)),
  'q08':('atlas_snapshot',lambda:occupancy(qs(2))),
  'q09':('atlas_snapshot',lambda:literals(qs(2))),
  'q10':('atlas_multi_snapshot',q10),
  'q11':('atlas_evidence_lookup_batch',q11),
  'q12':('atlas_explicit_unanswerable',lambda:{'missing_source_rejected':reject(lambda:snapshot(dbread(),'0'*64))}),
  'q13':('atlas_explicit_unanswerable',q13),
  'q14':('atlas_source_context',q14),
  'q15':('public_registry',q15),'q16':('public_registry',q16),'q17':('public_registry',q17),'q18':('public_registry',q18),
  'q19':('atlas_scope_guard',lambda:{'private_without_flag_rejected':reject(lambda:read_db(db))})}
def run(db):
 pin(HERE/'EXPECTED.json','2bbabbab62896734c6f92d08238f33ae4c82e521c8da6a854aa362a8e1fed407')
 pin(HERE.parent/'snapshot.py','3dd1c5eb14925080b122e081137e1e6e7c9e0bde40e6c62ff2f347c17d0841b4')
 pin(HERE.parent/'PUBLIC-FILES.json','d736ad63aadda25d437cff1bccbb276d912975ec95efb180922524102ab2b3af')
 pin(db,'a625f60627412bcc529161203219f6982ca5f672b996aecec4d0dabe718c90a0')
 e=load_registry_module();expected=json.loads((HERE/'EXPECTED.json').read_text());queries=suite(db,e)
 assert set(queries)==set(expected['questions']) and len(queries)==expected['query_count']==19
 timings=collections.defaultdict(list);status=collections.Counter()
 for rep in range(expected['repetitions']):
  for key,(group,run) in queries.items():
   start=time.process_time_ns();result=run();ms=(time.process_time_ns()-start)/1e6
   # Typed dict equality (including boolean vs integer) via canonical JSON.
   if json.dumps(result,sort_keys=True)!=json.dumps(expected['questions'][key],sort_keys=True):
    raise ValueError('typed expected answer failed '+key)
   timings[group].append(ms);timings['all'].append(ms);status[key]+=1
 return {'scope':'Nineteen predeclared typed questions over exact current private reviewed still metadata and fixed 17-record public result index; three repetitions each. No raw source read, no new ML accuracy, no model output, no live/independent game qualifier. Counts/booleans only. Full CPU query includes exact read, integrity validation, decoding and answer extraction; startup/import, database construction and output writes excluded. No cache or throughput claim. Batch question traverses 78 existing claim/evidence contributors each repetition; never pool latency scopes for engine speed.','questions':19,'repetitions':3,'typed_invocations_passed':sum(status.values()),'all_unique_questions_passed':len(status),'per_question_pass_repetitions':dict(status),'complete_evidence_contributors_per_batch_query':78,'source_bound_cross_source_mismatches':0,'cpu_query_ms':{k:metrics(v) for k,v in timings.items()},'source_current_live_qualification':False,'trusted_machine_facts':0}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('db',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 if a.out.exists():raise SystemExit('no overwrite')
 d=run(a.db)
 with a.out.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
 print(json.dumps(d,indent=2))
