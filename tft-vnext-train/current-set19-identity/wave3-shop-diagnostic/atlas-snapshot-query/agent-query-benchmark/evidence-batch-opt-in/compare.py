"""Same private DB and 19 typed questions; change only complete evidence batch q11."""
import argparse,collections,cProfile,json,pstats,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bench import (pin,h,load_registry_module,suite,SOURCES,metrics,read_db,validate,evidence,snapshot)
from context import EvidenceContext
DB_SHA='a625f60627412bcc529161203219f6982ca5f672b996aecec4d0dabe718c90a0'
def exact(a,b):return json.dumps(a,sort_keys=True,ensure_ascii=False,allow_nan=False)==json.dumps(b,sort_keys=True,ensure_ascii=False,allow_nan=False)
def optimized_q11(db,db_sha):
 n=0;support=collections.Counter();mismatch=0;seen=set()
 with EvidenceContext(db,db_sha,private_local=True) as context:
  for sh in SOURCES:
   q=context.query_snapshot(sh)
   for row in q['reviewed_slot_records']:
    for f in row['fields'].values():
     claim=f['claim_id'];assert claim not in seen;seen.add(claim)
     ev=context.lookup(claim);n+=1
     assert ev['claim']['status']==f['status'] and ev['claim']['value']==f['value']
     mismatch+=int(ev['source']['sha256']!=sh or ev['subject']['still_id']!=ev['still']['id'])
     for r in ev['evidence']:
      support[r['kind']]+=1;mismatch+=int(r['still_id']!=ev['still']['id'] or r['source_id']!=ev['source']['id'])
 return {'claims':n,'evidence_contributors':sum(support.values()),'visible_pixel_contributors':support['visible_pixels'],'review_note_contributors':support['review_note'],'cross_source_mismatches':mismatch}
def exact_parity(db):
 d=read_db(db,private=True);seen=set();lookup_count=0;contributor_count=0
 with EvidenceContext(db,DB_SHA,private_local=True) as ctx:
  for sh in SOURCES:
   q=snapshot(d,sh);assert exact(q,ctx.query_snapshot(sh))
   for r in q['reviewed_slot_records']:
    for value in r['fields'].values():
     key=value['claim_id'];assert key not in seen;seen.add(key)
     old=evidence(d,key);new=ctx.lookup(key);assert exact(old,new)
     contributor_count+=len(new['evidence']);lookup_count+=1
     # Mutating caller-owned result cannot change subsequent context lookup.
     new['claim']['note']='caller attempted local mutation'
     assert exact(old,ctx.lookup(key))
 assert lookup_count==contributor_count==78
 try:ctx.lookup(next(iter(seen)));raise AssertionError('closed context still readable')
 except ValueError:pass
 return {'same_source_snapshots_exact':3,'complete_claim_dictionaries_exact':lookup_count,'source_contributor_links_exact':contributor_count,'copy_mutation_isolated':True,'closed_context_rejected':True}
def pr_counts(fn):
 p=cProfile.Profile();p.enable();out=fn();p.disable()
 c=collections.Counter()
 for (file,line,name),stat in pstats.Stats(p).stats.items():
  base=Path(file).name
  if (base,name) in (('still_contract.py','validate'),('still_store.py','evidence'),('still_store.py','read_db'),('context.py','lookup')):
   c[base+':'+name]+=stat[1]
 return out,dict(c)
def separate_timing(db):
 cold={'old_validated_read':[],'opt_in_verified_context':[]};cold_wall={k:[] for k in cold}
 for rep in range(3):
  order=('old_validated_read','opt_in_verified_context') if rep%2==0 else ('opt_in_verified_context','old_validated_read')
  for label in order:
   start=time.process_time_ns();wall=time.perf_counter_ns()
   if label=='old_validated_read':d=read_db(db,private=True)
   else:ctx=EvidenceContext(db,DB_SHA,private_local=True)
   cold[label].append((time.process_time_ns()-start)/1e6);cold_wall[label].append((time.perf_counter_ns()-wall)/1e6)
   if label=='opt_in_verified_context':ctx.close()
 d=read_db(db,private=True)
 keys=[v['claim_id'] for sh in SOURCES for r in snapshot(d,sh)['reviewed_slot_records'] for v in r['fields'].values()]
 assert len(keys)==len(set(keys))==78
 warm={'old_already_read_full_evidence':[],'opt_in_already_indexed_full_evidence':[]};warm_wall={k:[] for k in warm}
 gold=[evidence(d,k) for k in keys]
 with EvidenceContext(db,DB_SHA,private_local=True) as ctx:
  for rep in range(3):
   order=('old_already_read_full_evidence','opt_in_already_indexed_full_evidence') if rep%2==0 else ('opt_in_already_indexed_full_evidence','old_already_read_full_evidence')
   for label in order:
    start=time.process_time_ns();wall=time.perf_counter_ns()
    got=[evidence(d,k) for k in keys] if label=='old_already_read_full_evidence' else [ctx.lookup(k) for k in keys]
    warm[label].append((time.process_time_ns()-start)/1e6);warm_wall[label].append((time.perf_counter_ns()-wall)/1e6)
    assert exact(gold,got)
 return {'cold_distinct_scope_cpu_ms':{k:metrics(v) for k,v in cold.items()},'warm_same_78_payload_batch_cpu_ms':{k:metrics(v) for k,v in warm.items()},'cold_distinct_scope_wall_ms':{k:metrics(v) for k,v in cold_wall.items()},'warm_same_78_payload_batch_wall_ms':{k:metrics(v) for k,v in warm_wall.items()},'full_payload_warm_parity':True}
def setup(db):
 pin(HERE/'TIMING-SUPPLEMENT.md','acd239ecf388dc591fcc20f20a11d91784b7436dab0f99d3e74f7e4301443af4')
 pin(HERE/'PLAN.md','917cdb5968b352332d7a26704b69e2334f0f3c0b1987248bae4894e1fe205ae9')
 pin(HERE.parent/'bench.py','6ed8d1f24a98626d420663d58665d6d1a0e57061ef44e44f3ea3f997f2c15bff')
 pin(HERE.parent/'EXPECTED.json','2bbabbab62896734c6f92d08238f33ae4c82e521c8da6a854aa362a8e1fed407')
 pin(HERE.parent/'PUBLIC-FILES.json','2e9ae1888e2ce9d8174e06ca9251bc31ea0d7759732859a4ef44a18c4419b60a')
 pin(db,DB_SHA)
 return json.loads((HERE.parent/'EXPECTED.json').read_text())
def run(db):
 expected=setup(db);parity=exact_parity(db)
 e=load_registry_module();old=suite(db,e);new=dict(old);new['q11']=('atlas_evidence_lookup_batch',lambda:optimized_q11(db,DB_SHA))
 expect=expected['questions'];expect_batch=expect['q11']
 # Profile invocation counts only; profiled timings excluded.
 po,oc=pr_counts(old['q11'][1]);pn,nc=pr_counts(new['q11'][1]);assert exact(po,pn) and exact(po,expect_batch)
 passes=collections.defaultdict(collections.Counter);cpu=collections.defaultdict(list);walltimes=collections.defaultdict(list)
 for rep in range(expected['repetitions']):
  order=(('old',old),('opt_in',new)) if rep%2==0 else (('opt_in',new),('old',old))
  for label,queries in order:
   for key,(group,invoke) in queries.items():
    t=time.process_time_ns();w=time.perf_counter_ns();result=invoke();ms=(time.process_time_ns()-t)/1e6;wallms=(time.perf_counter_ns()-w)/1e6
    if not exact(result,expect[key]):raise ValueError('typed parity failure '+label+'/'+key)
    passes[label][key]+=1
    if key=='q11':cpu[label].append(ms);walltimes[label].append(wallms)
 times={k:metrics(v) for k,v in cpu.items()}
 separated=separate_timing(db)
 return {'scope':'One exact authorized private SQLite release, 19 predeclared deterministic questions per arm three repetitions each, only full 78-claim evidence batch q11 uses opt-in context. Prior registry and other questions unchanged controls. Full CPU query timing includes file digest checks, verified read, schema/context indexing and answer extraction; excludes imports, source media, output storage. No persistent cache, new recognition accuracy, current-live or production claims.','exact_full_payload_parity':parity,'questions_per_arm':19,'invocations_passed':{k:sum(v.values()) for k,v in passes.items()},'unique_questions_passed':{k:len(v) for k,v in passes.items()},'profile_call_counts_not_timed':{'old':oc,'opt_in':nc},'q11_cpu_ms':times,'q11_wall_ms':{k:metrics(v) for k,v in walltimes.items()},'separate_timing':separated,'median_cpu_ratio_old_over_opt_in':times['old']['p50_ms']/times['opt_in']['p50_ms'],'trusted_machine_facts':0,'qualification':False,'default_changed':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('db',type=Path);p.add_argument('out',type=Path,nargs='?');p.add_argument('--parity-only',action='store_true');a=p.parse_args()
 if a.parity_only:
  setup(a.db);print(json.dumps(exact_parity(a.db),indent=2))
 else:
  if a.out is None or a.out.exists():raise SystemExit('new aggregate path required')
  d=run(a.db)
  with a.out.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
  print(json.dumps(d,indent=2))
