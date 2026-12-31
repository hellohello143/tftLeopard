"""Bounded opt-in shop/reference composite planner. Local rows remain private; no inferred current join."""
from __future__ import annotations
import argparse,collections,contextlib,hashlib,importlib.util,json,os,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
STATIC=ROOT/'tft-intelligence/static-semantic-query'
CTX=ROOT/'tft-vnext-train/current-set19-identity/wave3-shop-diagnostic/atlas-snapshot-query/agent-query-benchmark/evidence-batch-opt-in'
MANIFEST_SHA='d7a6a7a590c86613e45de0fe960a4eb5a104f4f2a5d4264f16df906fff843fd3'
ROWS_SHA='a4d0f817ebdc3da9fb8c99cb037a4c7b95c5a6e508c0392613d30a6a9e03e3cf'
SCOPE='private_retrospective_still_and_independent_static_reference'
HEX=re.compile('[0-9a-f]{64}')
def require(ok,msg):
 if not ok:raise ValueError(msg)
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def module(p,name):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def dependencies():
 for p,h in [(STATIC/'query.py','5e74b00075cb86e0ad439d42eb96d17594430e2d1e87bfaa2e8d6729143103ed'),(STATIC/'PUBLIC-FILES.json','ee187f31af6548bc820a0d5bcdf40b2b4021d06e2de3e06ac2245bedd62bad99'),(CTX/'context.py','9715f1b31b49d177d10f808d220a97405d8bd8acad5f3b89c7eb6cef283c43b8'),(CTX/'PUBLIC-FILES.json','5f126cbb522ba36ff2e3597c148e873b571253cba1bf4c243900214eccd48481')]:
  require(digest(p)==h,'dependency pin changed '+p.name)
 return module(CTX/'context.py','opt_in_atlas_context'),module(STATIC/'query.py','pinned_static_semantic')
def validate_ref(q):
 require(type(q) is dict and set(q)=={'version','locale','kind','filters'},'invalid reference coordinates')
 require(type(q['version']) is str and re.fullmatch(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}',q['version']),'exact reference version required')
 require(type(q['locale']) is str and re.fullmatch(r'[a-z]{2}_[A-Z]{2}',q['locale']),'exact locale required')
 require(q['kind']=='champion' and type(q['filters']) is dict and set(q['filters'])<= {'provider_id','cost','name'},'pilot exact champion fields only')
 for k,v in q['filters'].items():require(type(v) is (int if k=='cost' else str),'invalid filter type')
 require(all(1<=len(v)<=128 for v in q['filters'].values() if type(v) is str),'empty/long text filter')
def validate_batch(rows):
 require(type(rows) is list and 1<=len(rows)<=24,'bounded typed question list required')
 shapes={'offer':{'source_sha256','slot_index'},'source_completeness':{'source_sha256'},'compare_offer_reference':{'source_sha256','slot_index','reference'},'reference_coverage':{'reference'},'as_of_current':{'source_sha256'}}
 seen=set()
 for q in rows:
  require(type(q) is dict and type(q.get('kind')) is str and q.get('kind') in shapes,'unsupported question type')
  require(set(q)=={'id','kind'}|shapes[q['kind']],'unexpected/missing question field')
  require(type(q['id']) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',q['id']) and q['id'] not in seen,'duplicate or invalid question id')
  seen.add(q['id'])
  if 'source_sha256' in q:require(type(q['source_sha256']) is str and HEX.fullmatch(q['source_sha256']),'exact source SHA required')
  if 'slot_index' in q:require(type(q['slot_index']) is int and 1<=q['slot_index']<=5,'absolute indexed slot required')
  if 'reference' in q:validate_ref(q['reference'])
def reference_coverage(static,q,catalog):
 if q['locale']!='en_US':
  return {'scope':'static_provider_reference_only','version':q['version'],'locale':q['locale'],'kind':q['kind'],'status':'unsupported_exact_reference_locale','matching_definitions':None,'unresolved_definitions':None,'verified_game_build':False,'verified_set_queue_mapping':False}
 return static.run(dict(q,scope='static_provider_reference_only',mode='coverage',offset=0,limit=20),root=ROOT/'tft-intelligence',db=catalog,manifest_sha=MANIFEST_SHA,row_sha=ROWS_SHA)
def batch(rows,db,db_sha,catalog,*,private_local=False):
 validate_batch(rows);require(private_local is True,'explicit private local flag required')
 ctxmod,static=dependencies()
 observed=any(q['kind'] in ('offer','source_completeness','compare_offer_reference') for q in rows)
 scope=ctxmod.EvidenceContext(db,db_sha,private_local=True) if observed else contextlib.nullcontext(None)
 snap_cache={};claim_cache={};ref_cache={};records=[];counts=collections.Counter()
 with scope as ctx:
  def get_snap(sh):
   if sh not in snap_cache:
    counts['snapshot_reads']+=1
    try:snap_cache[sh]=ctx.query_snapshot(sh)
    except ValueError as e:
     if str(e)!='exact known source SHA required':raise
     snap_cache[sh]=None
   return snap_cache[sh]
  def claim_lookup(sh,f):
   key=f['claim_id'];counts['claim_reference_uses']+=1
   if key not in claim_cache:
    claim_cache[key]=ctx.lookup(key);counts['claim_evidence_reads']+=1
   ev=claim_cache[key]
   require(ev['source']['sha256']==sh and ev['claim']['status']==f['status'] and ev['claim']['value']==f['value'],'cross-source or typed claim mismatch')
   require(all(e['source_id']==ev['source']['id'] and e['still_id']==ev['still']['id'] for e in ev['evidence']),'cross-source evidence contributor')
   return key
  def claim_refs(sh,slots):
   return [claim_lookup(sh,f) for slot in slots for f in slot['fields'].values()]
  def reference(q):
   canonical=canon(q);key=hashlib.sha256(canonical.encode()).hexdigest();counts['static_reference_uses']+=1
   if key not in ref_cache:
    if q['locale']!='en_US':counts['unsupported_reference_not_run']+=1
    else:counts['static_reference_calls']+=1
    ref_cache[key]=reference_coverage(static,q,catalog)
   else:counts['reused_reference_uses']+=1
   return key
  for q in rows:
   kind=q['kind'];r={'id':q['id'],'kind':kind,'claim_refs':[],'scope':SCOPE}
   if kind=='as_of_current':
    records.append(r|{'status':'refused_current_or_temporal_scope','reason':'static still only; no captured game time, exact build, current visibility or authorized current-state bridge'})
    continue
   if kind=='reference_coverage':
    records.append(r|{'status':'reference_only','reference_key':reference(q['reference'])});continue
   sh=q['source_sha256'];snap=get_snap(sh);r['source_sha256']=sh
   if snap is None:
    records.append(r|{'status':'unknown_source_sha'});continue
   r.update(capture_status=snap['capture_status'],patch_status=snap['patch_status'],temporal_scope=snap['temporal_scope'])
   slots=snap['reviewed_slot_records']
   if kind=='source_completeness':
    r.update(status='reviewed_still_only',slots=slots,absolute_slots_without_indexed_review=snap['absolute_slots_without_indexed_review'])
    r['claim_refs']=claim_refs(sh,slots)
   else:
    selected=[s for s in slots if s['absolute_slot_index']==q['slot_index']]
    require(len(selected)<=1,'ambiguous indexed slot claim')
    if not selected:
     records.append(r|{'status':'unknown_index_unreviewed'});continue
    slot=selected[0];r.update(status='reviewed_still_only',slot=slot);r['claim_refs']=claim_refs(sh,[slot])
    if kind=='compare_offer_reference':
     # No observed→reference mapping is established by visual literal+later reference.
     r.update(reference_key=reference(q['reference']),join_status='unknown_no_verified_observation_reference_bridge',observed_reference_identity=None,observed_reference_price_match=None)
   records.append(r)
 counts['reused_claim_reads']=counts['claim_reference_uses']-counts['claim_evidence_reads']
 counts['complete_unique_evidence_contributors']=sum(len(v['evidence']) for v in claim_cache.values())
 return {'scope':SCOPE,'questions':records,'evidence_catalog':claim_cache,'reference_catalog':ref_cache,'read_counts':dict(counts),'current_or_live_observation':False,'machine_fact_promotion':False}
def parse_request(raw):
 def pairs(xs):
  d={}
  for k,v in xs:
   require(k not in d,'duplicate JSON request key');d[k]=v
  return d
 def invalid_constant(_):raise ValueError('nonfinite request constant')
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid_constant)
def private_write(p,d):
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('request',type=Path);p.add_argument('atlas_db',type=Path);p.add_argument('atlas_db_sha');p.add_argument('static_catalog',type=Path);p.add_argument('out',type=Path);p.add_argument('--private-local',action='store_true');a=p.parse_args()
 if not a.private_local:p.error('explicit private local flag required')
 if a.request.stat().st_size>65536:p.error('request too large')
 result=batch(parse_request(a.request.read_text()),a.atlas_db,a.atlas_db_sha,a.static_catalog,private_local=True);private_write(a.out,result);print('Wrote source-local private composite result.')
