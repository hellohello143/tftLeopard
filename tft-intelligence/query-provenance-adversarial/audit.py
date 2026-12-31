"""Generated provenance counterfactuals + actual private exact replay only."""
import argparse,collections,copy,json,shutil,sqlite3,sys,tempfile
from pathlib import Path
from verify import HERE,SCHEMA,COMPOSITE,digest,modules,verify_composite,verify_temporal,temporal_expected,strict,require
ROOT=HERE.parents[1]
ATLAS=ROOT/'tft-vnext-train/still-evidence-atlas'
sys.path.insert(0,str(ATLAS))
from still_builder import Builder,ident
from still_contract import validate as still_validate
from still_store import build as still_build
CAT_SHA='514c88b6a26a85d62d5ad9a1eafaac86b8e500fa8db48a0fa8330a1dee69f9db'
ACTUAL_SHA='a625f60627412bcc529161203219f6982ca5f672b996aecec4d0dabe718c90a0'
def rejected(fn):
 try:fn()
 except ValueError:return True
 return False
def make_still():
 b=Builder(private=False,label='Generated two-source adversarial provenance fixture')
 r=ident('reviewer','generated-provenance')
 for outer,sha in enumerate(('a'*64,'b'*64)):
  s=b.still(sha=sha,locator='generated-no-media',group_key='source-'+str(outer),width=200,height=100)
  screen=b.subject(s,'screen','screen')
  entries=[(1,True),(2,True),(3,False)] if outer==0 else [(1,True),(None,None)]
  for i,(idx,occ) in enumerate(entries):
   local='indexed-slot-'+str(idx) if idx is not None else 'unindexed-visible-record-'+str(i+1)
   sub=b.subject(s,'shop_slot',local,screen)
   pos=[10+40*i,20,45+40*i,60]
   ev=b.evidence(s,'visible_pixels','generated#'+local,'generated',pos,'c'*64,'generated_signal')
   for field,value in [('geometry.shop_slot',pos if occ is not None else None),('slot.occupied',occ),('slot.visibility',True if occ is not None else None),('shop.identity',None)]:
    b.claim(s,sub,field,'manual_label','known' if value is not None else 'unknown','reviewed_geometry' if value is not None and field.startswith('geometry') else 'visible_pixels' if value is not None else 'unknown',value=value,evidence=[ev],reviewer=r)
   for k,v in [('name','Generated '+str(i) if occ is True else None),('price','3' if occ is True else None)]:
    ch=b.subject(s,'hud_field',local+'#printed-'+k,sub)
    roi=[pos[0]+1,pos[1]+1,pos[2]-1,pos[3]-1]
    ce=b.evidence(s,'visible_pixels','generated#'+local+'#'+k,'generated',roi,'d'*64,'generated_signal')
    b.claim(s,ch,'hud.text_raw','manual_label','known' if v is not None else 'unknown','visible_text' if v is not None else 'unknown',value=v,evidence=[ce],reviewer=r)
 return b.finish()
def still_controls(d):
 r=copy.deepcopy(d);ix=still_validate(r)
 # Same still and visible ROI, wrong printed-text subject: schema cannot decide which text is correct.
 a=next(c for c in r['claims'] if c['field']=='hud.text_raw' and c['status']=='known')
 b=next(c for c in r['claims'] if c['field']=='hud.text_raw' and c['status']=='known' and c['still_id']==a['still_id'] and c['subject_id']!=a['subject_id'] and c['value']!=a['value'])
 link=next(l for l in r['claim_evidence'] if l['claim_id']==a['id'])
 other=next(l for l in r['claim_evidence'] if l['claim_id']==b['id']);link['evidence_id']=other['evidence_id']
 same_still_accepted=not rejected(lambda:still_validate(r))
 x=copy.deepcopy(d);link=next(l for l in x['claim_evidence'] if l['claim_id']==a['id'])
 other=next(e for e in x['evidence'] if e['still_id']!=a['still_id']);link['evidence_id']=other['id']
 cross_rejected=rejected(lambda:still_validate(x))
 x=copy.deepcopy(d);c=next(c for c in x['claims'] if c['status']=='unknown');c['value']=False
 unknown_false_rejected=rejected(lambda:still_validate(x))
 x=copy.deepcopy(d);x['sources'][1]['sha256']=x['sources'][0]['sha256']
 duplicate_group_rejected=rejected(lambda:still_validate(x))
 return {'same_still_wrong_text_roi_structurally_accepted':same_still_accepted,'cross_still_evidence_rejected':cross_rejected,'unknown_false_value_rejected':unknown_false_rejected,'same_hash_different_group_rejected':duplicate_group_rejected}
def temporal_fixture(td):
 p=SCHEMA/'example/release.json';require(digest(p)=='29ad635e6fa4cc55aacff60b2eb70287083f9b9edb70b473627b97595ae75a10','generated fixture pin')
 d=json.loads(p.read_text());original=d['events'][0];e=copy.deepcopy(original);e['id']='evt-generated-record-B';e['earliest_ms']=102;d['events'].append(e)
 for j,r in enumerate(list(d['event_inputs'])):d['event_inputs'].append(dict(r,id='event-B-input-'+str(j),event_id=e['id']))
 for j,r in enumerate(list(d['event_evidence'])):d['event_evidence'].append(dict(r,id='event-B-evidence-'+str(j),event_id=e['id']))
 td.validate(d)
 return d
def temporal_controls(td,d):
 x=copy.deepcopy(d);next(r for r in x['fact_evidence'] if r['fact_id']=='gold-review')['evidence_id']='frame-200'
 future_rejected=rejected(lambda:td.validate(x))
 x=copy.deepcopy(d);unit=next(r for r in x['entities'] if r['id']=='unit-a');x['entities'].append(dict(unit,id='unit-generated-B',catalog_key='demo:unit_b'))
 x['events'][0]['target_id']='unit-generated-B'
 mismatched_target_accepted=not rejected(lambda:td.validate(x))
 x=copy.deepcopy(d);x['event_evidence'][0]['evidence_id']='frame-100'
 early_wrong_evidence_accepted=not rejected(lambda:td.validate(x))
 return {'future_input_evidence_rejected':future_rejected,'same_game_wrong_association_structurally_accepted':mismatched_target_accepted,'same_game_wrong_event_span_structurally_accepted':early_wrong_evidence_accepted}
def req(id,kind,**kw):return {'id':id,'kind':kind,**kw}
def composite_requests():
 a='a'*64;b='b'*64
 return [req('offer_a1','offer',source_sha256=a,slot_index=1),req('offer_a2','offer',source_sha256=a,slot_index=2),req('empty_a3','offer',source_sha256=a,slot_index=3),req('all_a','source_completeness',source_sha256=a),req('offer_b1','offer',source_sha256=b,slot_index=1),req('all_b','source_completeness',source_sha256=b),req('unknown_a5','offer',source_sha256=a,slot_index=5),req('asof','as_of_current',source_sha256=a),req('reference','compare_offer_reference',source_sha256=a,slot_index=1,reference={'version':'16.24.1','locale':'en_US','kind':'champion','filters':{'cost':3}})]
def composite_mutations(base):
 def edit(fn):
  d=copy.deepcopy(base);fn(d,{q['id']:q for q in d['questions']});return d
 def subject(d,q):q['offer_a1']['slot']['slot_subject']=q['offer_a2']['slot']['slot_subject']
 def source(d,q):q['offer_a1']['source_sha256']=q['offer_b1']['source_sha256']
 def swap_ref(d,q):
  a=q['offer_a1']['slot']['fields']['printed-name']['claim_id'];b=q['offer_a2']['slot']['fields']['printed-name']['claim_id']
  d['evidence_catalog'][a]['evidence']=copy.deepcopy(d['evidence_catalog'][b]['evidence'])
 def canonical(d,q):
  q['offer_a1']['slot']['fields']['shop.identity']['status']='known';q['offer_a1']['slot']['fields']['shop.identity']['value']='generated:wrong'
 def false_blank(d,q):q['unknown_a5']['status']='reviewed_still_only';q['unknown_a5']['slot']=copy.deepcopy(q['empty_a3']['slot'])
 def false_current(d,q):q['asof']['status']='reviewed_current_live';d['current_or_live_observation']=True
 def wrong_ref(d,q):d['reference_catalog'][q['reference']['reference_key']]['version']='16.24.2'
 def cross_link(d,q):q['offer_a1']['claim_refs'][0]=q['offer_b1']['claim_refs'][0]
 def wrong_bool(d,q):q['empty_a3']['slot']['fields']['slot.occupied']['value']=0
 return {k:edit(f) for k,f in [('wrong_subject_same_source',subject),('wrong_source',source),('wrong_same_still_contributor',swap_ref),('false_canonical_known',canonical),('invented_empty_unreviewed_slot',false_blank),('false_current_scope',false_current),('wrong_reference_version',wrong_ref),('cross_source_claim_reference',cross_link),('false_changed_to_zero',wrong_bool)]}
def temporal_mutations(results):
 state100=results['state100'];hidden150=results['hidden150'];timeline200=results['timeline200'];trace=results['trace_a'];other=results['trace_b']
 wrong=copy.deepcopy(state100);wrong['fields'][0]['subject_id']='player-b'
 wrong_fact=copy.deepcopy(state100);wrong_fact['fields'][0]['claims'][0]['id']='other-unrelated-fact'
 stale=copy.deepcopy(state100)
 future=copy.deepcopy(timeline200)
 swap=copy.deepcopy(trace);swap['claim_id']=other['claim_id']
 missing=copy.deepcopy(trace);missing['evidence'].pop()
 wrong_holder=copy.deepcopy(timeline200);wrong_holder[0]['target_id']='unit-generated-B'
 false_hidden=copy.deepcopy(hidden150);false_hidden['fields'][0]['claims'][0]['status']='known';false_hidden['fields'][0]['claims'][0]['value']=[]
 return {'wrong_subject':('state100',wrong),'wrong_fact_record':('state100',wrong_fact),'stale_decision_response':('hidden150',stale),'future_event_before_cutoff':('timeline150',future),'same_source_event_id_swap':('trace_a',swap),'missing_event_evidence_contributor':('trace_a',missing),'wrong_association_target':('timeline200',wrong_holder),'false_empty_hidden_status':('hidden150',false_hidden)}
def run():
 require(digest(HERE/'PLAN.md')=='c5122a1c75817b588742f0599e48c6c44537bd2d14792607c3b9af45c1833187','plan pin')
 planner,agent,td=modules();catalog=HERE.parent/'catalog.sqlite'
 result={}
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);still=make_still();controls=still_controls(still)
  require(all(controls.values()),'unexpected structural still guard result')
  sdb=t/'generated-still.sqlite';still_build(still,sdb);sd=digest(sdb);requests=composite_requests()
  baseline=planner.batch(requests,sdb,sd,catalog,private_local=True)
  require(verify_composite(sdb,sd,catalog,CAT_SHA,requests,baseline,private_local=True),'exact generated composite failed')
  require(any(q['status']=='unknown_index_unreviewed' for q in baseline['questions']) and any(q['status']=='refused_current_or_temporal_scope' for q in baseline['questions']),'missing valid refusal controls')
  cm={k:rejected(lambda v=v:verify_composite(sdb,sd,catalog,CAT_SHA,requests,v,private_local=True)) for k,v in composite_mutations(baseline).items()}
  require(all(cm.values()),'composite mutation accepted')
  temporal=temporal_fixture(td);guards=temporal_controls(td,temporal);require(all(guards.values()),'unexpected temporal input guard result')
  db=t/'generated-temporal.sqlite';td.build(temporal,db);dbsha=digest(db)
  host={'mode':'decision','game':'game-A','pov':'pA','cutoff':200}
  research={'mode':'research'}
  calls={'state100':({'name':'state_at','arguments':{'at_ms':100}},host),'hidden150':({'name':'state_at','arguments':{'at_ms':150}},host),'timeline150':({'name':'events_to','arguments':{'at_ms':150}},host),'timeline200':({'name':'events_to','arguments':{'at_ms':200}},host),
         'trace_a':({'name':'trace_evidence','arguments':{'kind':'event','id':'evt-equip'}},research),'trace_b':({'name':'trace_evidence','arguments':{'kind':'event','id':'evt-generated-record-B'}},research)}
  clean=td.open_db(db)
  try:
   valid={k:agent.dispatch(clean,q,**h) for k,(q,h) in calls.items()}
   controls_future=rejected(lambda:agent.dispatch(clean,{'name':'events_to','arguments':{'at_ms':201}},**host))
  finally:clean.close()
  require(controls_future,'host cutoff guard failed')
  require(len(valid['timeline150'])==0 and len(valid['timeline200'])==2 and valid['trace_a']['claim_id']!=valid['trace_b']['claim_id'],'separate event records not retained')
  # The two records share exactly the same source hash/pointer set. This is a generated record test, not separate physical events.
  ea={(e['sha256'],e['pointer']) for e in valid['trace_a']['evidence']};eb={(e['sha256'],e['pointer']) for e in valid['trace_b']['evidence']};require(ea==eb and bool(ea),'same-source record test not configured')
  ok={k:verify_temporal(db,dbsha,calls[k][0],v,**calls[k][1]) for k,v in valid.items()};require(all(ok.values()),'valid temporal output rejected')
  tm={k:rejected(lambda key=key,v=v:verify_temporal(db,dbsha,calls[key][0],v,**calls[key][1])) for k,(key,v) in temporal_mutations(valid).items()}
  require(all(tm.values()),'temporal response mutation accepted')
  # Separate actual historical guard gap: read-only dispatch does not itself verify the DB's sealed digest.
  altered=t/'generated-tampered.sqlite';shutil.copyfile(db,altered)
  with sqlite3.connect(altered) as conn:
   triggers=conn.execute("select name from sqlite_master where type='trigger' and tbl_name='facts' and upper(sql) like '%BEFORE UPDATE%'").fetchall()
   require(bool(triggers),'generated update guard absent')
   for (trig,) in triggers:conn.execute('DROP TRIGGER "'+trig.replace('"','""')+'"')
   conn.execute("update facts set value='999' where id='gold-review'")
  with td.open_db(altered) as conn:
   changed=agent.dispatch(conn,calls['state100'][0],**host)
  require(strict(changed)!=strict(valid['state100']),'altered DB not observed by existing direct query')
  trusted_reject=rejected(lambda:verify_temporal(altered,dbsha,calls['state100'][0],changed,**host))
  even_rehashed_reject=rejected(lambda:verify_temporal(altered,digest(altered),calls['state100'][0],changed,**host))
  require(trusted_reject and even_rehashed_reject,'verified read accepted tampered database')
  result={'generated_still_input_guards':controls,'generated_temporal_input_guards':guards|{'future_host_cutoff_rejected':controls_future},
   'generated_valid_composite_questions_preserved':len(requests),'generated_valid_temporal_responses_preserved':len(ok),'generated_composite_mutations_rejected':sum(cm.values()),'generated_temporal_mutations_rejected':sum(tm.values()),'generated_composite_mutation_results':cm,'generated_temporal_mutation_results':tm,
   'same_source_hash_distinct_event_records_preserved':2,'existing_unverified_direct_query_observed_altered_generated_db':True,'trusted_file_digest_refused_altered_db':trusted_reject,'altered_payload_digest_refused_even_when_file_rehashed':even_rehashed_reject}
 # Actual parity only: exact original private response; don't change private values.
 sys.path.insert(0,str(COMPOSITE))
 from audit import questions as reviewed_questions
 actual_path=ROOT/'tft-vnext-train/current-set19-identity/wave3-shop-diagnostic/atlas-snapshot-query/private/wave3-reviewed-only.sqlite'
 prior=json.loads((COMPOSITE/'private/composite-private-result.json').read_text())
 actual_ok=verify_composite(actual_path,ACTUAL_SHA,catalog,CAT_SHA,reviewed_questions(),prior,private_local=True)
 require(actual_ok,'existing private output parity mismatch')
 result.update(actual_private_composite_exact_parity=actual_ok,actual_private_questions=len(prior['questions']),actual_private_evidence_payloads=len(prior['evidence_catalog']),semantic_accuracy_claimed=False,source_media_read=False,default_changed=False)
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args()
 if a.out.exists():raise SystemExit('no overwrite')
 d=run()
 with a.out.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
 print(json.dumps(d,indent=2))
