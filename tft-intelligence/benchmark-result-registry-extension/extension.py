"""Versioned additive public benchmark index; no new inference or cross-scope pooling."""
from __future__ import annotations
import argparse,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=HERE.parent/'benchmark-result-registry/registry.py'
import hashlib
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if hashfile(BASE)!='9db1fa9b4f05894f8faee2ebd07523393c3863c355114b554a480bd246b9c906':raise ValueError('prior registry code pin changed')
spec=importlib.util.spec_from_file_location('pinned_registry',BASE); prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
need=prior.need;count=prior.count;num=prior.num
SCOPE={'generated':'synthetic','historical_real_video':'historical','prelaunch_real_stills':'real_rendered_dev','live_listing_capture_unverified':'real_rendered_dev','retained_development_diagnostic':'retained_diagnostic','actual_current_live':'current_live'}
FAMILIES=(*prior.FAMILIES,'shop_name_price','shop_geometry','contact_proxy','ctc_miss_diagnostic')
def pinset(root,p):
 need(p['schema']=='tftleopard-public-additive-registry-pins/1','invalid extension schema')
 need(set(p['sources'])=={'editorial_shop','rail_initial','rail_transfer','contact_proxy','ctc_miss','december_phase'},'source allowlist mismatch')
 return {k:prior.load_one(root,v) for k,v in p['sources'].items()}
def original(root,p):
 d=prior.load_one(root,p['prior_registry'])
 old=prior.load_one(root,p['prior_pins'])
 rows=prior.aggregate(root,old)
 need(rows==d['records'] and len(rows)==d['total_indexed_records'],'prior exact registry mismatch')
 return rows
def count_share(a,b):
 count(a);count(b);need(a<=b,'invalid numerator');return a/b if b else None
def rec(id,family,n,unit,g,creator_kind,source,dimensions,limitations,arms,artifact):
 count(n);count(g);need(family in FAMILIES,'unknown family')
 return {'id':id,'evidence_class':'prelaunch_real_stills' if source=='fanstanza_prelaunch' else 'live_listing_capture_unverified' if source=='december_phase' else 'retained_development_diagnostic',
 'query_scope':'real_rendered_dev','metric_family':family,'sample_count':n,'sample_unit':unit,'source_group_count':g,'source_group_basis':creator_kind,'source_relation':source,'raster_dimensions':dimensions,'arms':arms,'qualified':False,'production_default_promoted':False,'limitations':limitations,'artifact':artifact}
def shop(d):
 need(d['qualification'] is False and d['trusted_claims']==0,'invalid shop claim')
 sample=d['sample'];need(sample['source_families']==1 and sample['stills']==4,'source mismatch')
 arms={}
 for name,v in d['metrics'].items():
  t=v['totals']
  for field in ('name','price'):
   n=t[field+'_opportunities'];need(sum(count(t[field+'_'+s]) for s in ('exact','wrong','withheld'))==n,'shop denominator mismatch')
   count_share(t[field+'_grounded_exact'],t[field+'_exact'])
  need(t['name_opportunities']==12 and t['price_opportunities']==13 and t['pair_opportunities']==12,'unexpected reviewed labels')
  count_share(t['pair_grounded_exact'],t['pair_exact'])
  role='reviewed_card_geometry_assisted' if name.startswith('reviewed_card_') else 'unsupported_native_route' if name=='native_default' else 'whole_frame_resized_unchanged'
  arms[name]={'role':role,'counts':t,'status_counts':v['by_review_status'],'name_exact_fraction':count_share(t['name_exact'],12),'price_exact_fraction':count_share(t['price_exact'],13)}
 arms['native_default']['layout']=d['layout']['native']
 for name in ('resized_fused','resized_art_upper'):arms[name]['layout']=d['layout']['resized'];arms[name]['shared_inference_call']=True
 return arms
def geometry(d,transfer):
 if transfer:
  need(d['trusted_observations']==0 and d['frames']==3,'invalid transfer scope');rows=d['by_manual_presence']
  keys=('indexed_boxes','iou_ge_0_5','exact_boxes','occluded_unbounded_slots')
  n=sum(count(v['indexed_boxes']) for v in rows.values())
  matched=sum(count(v.get('iou_ge_0_5',0)) for v in rows.values());exact=sum(count(v.get('exact_boxes',0)) for v in rows.values())
  need(n==8 and exact<=matched<=n and sum(v['frames'] for v in rows.values())==3,'geometry denominator mismatch')
  return {'frozen_rail_gate':{'role':'rejected_next_match_transfer','by_review_presence':rows,'indexed_box_denominator':n,'matched_iou_ge_0_5':matched,'exact_boxes':exact,'recall':count_share(matched,n)},'original_native_router':{'role':'unsupported_native_size','unsupported_frames':3}}
 rows=d['groups'];need(d['trusted_observations']==0 and d['source_groups']==1,'invalid rail scope')
 for n in ('calibration_one','within_group_other_three'):
  v=rows[n];need(count(v['exact_box'])<=count(v['matched_iou_ge_0_5'])<=count(v['reviewed_card_boxes']),'bad geometry counts')
 return {'frozen_rail_gate':{'role':'single_family_development','by_split':rows},'original_native_router':{'role':'unsupported_native_size','unsupported_frames':5}}
def contact(d):
 need(d['qualification'] is False and d['switch_default'] is False and d['machine_actual_contact_marker'] is False,'contact scope changed')
 arms={}
 for cohort,rows in d['arms'].items():
  for name,v in rows.items():
   if name=='manual_only_full_reference_comparison':continue # duplicate, not additive
   n=count(v['pad_denominator']);need(n==v['point_error_denominator'],'proxy denominator mismatch')
   for r in ('r8','r12'):need(sum(count(v[r][k]) for k in ('correct','withheld','wrong_pad'))==n,'pad counts mismatch')
   arms[cohort+'/'+name]={'role':'approximate_visual_reference_oracle' if name=='approx_support_oracle' else 'manual_bbox_proxy' if name.startswith('manual_') else 'machine_bbox_proxy','proxy_metrics':v}
 return arms
def ctc(d):
 need(d['greedy_decision_and_score_replayed']==15,'CTC replay scope mismatch')
 arms={}
 for k,v in d['by_field'].items():
  n=count(v['views']);need(all(count(x)<=n for x in v['counts'].values()),'view denominator mismatch')
  arms[k]={'role':'fixed_previous_miss_views','views':n,'counts':v['counts'],'conditional_mass_distribution':v['distribution']}
 need(sum(v['views'] for v in arms.values())==15,'CTC total mismatch')
 return arms
def make(root,p):
 a=pinset(root,p);old=original(root,p)
 # Earlier records unchanged on disk and in output; query_scope derived only in view.
 rows=[dict(r,query_scope=SCOPE[r['evidence_class']]) for r in old]
 def add(k,*args,**kw):rows.append(rec(*args,artifact=p['sources'][k],**kw))
 add('editorial_shop','editorial_shop_names_prices','shop_name_price',4,'rendered_stills',1,'one prelaunch conservative creator group, overlapping earlier editorial HUD/body/contact','fanstanza_prelaunch',[1024,576],'Unmodified native refusal, full-frame 640x360 transform and supplied-card assisted arm distinct. Later 19.2 reference vs exact capture build unknown. Not deployed body or current native.',shop(a['editorial_shop']))
 add('rail_initial','rendered_shop_rail_initial','shop_geometry',5,'rendered_stills',1,'one claimed match, one creator; 1 calibration 3 correlated and 1 absent shop','penguin_dec12',[1000,525],'Template equal to manual rectangles by construction, not independent; no semantic shop truth, native unverified.',geometry(a['rail_initial'],False))
 add('rail_transfer','rendered_shop_rail_transfer_rejected','shop_geometry',3,'rendered_stills',1,'same creator different claimed match from Dec12 calibration; not independent creator','penguin_dec26',[768,403],'Independent source-only reviewer; 8 bounded boxes, 2 unbounded occluded. Compatible observed content but all withheld. Exact build/native unknown; rejected transfer.',geometry(a['rail_transfer'],True))
 add('contact_proxy','editorial_contact_proxy','contact_proxy',1,'rendered_still',1,'same prelaunch family and earlier matched body/hand traced geometry','fanstanza_prelaunch',[1024,576],'7 approximate visual support refs, 2-reference conservative overlapping subset. No anatomical foot-contact, ownership, support stationarity or new game claim. No pooling.',contact(a['contact_proxy']))
 add('ctc_miss','editorial_fixed_miss_ctc','ctc_miss_diagnostic',15,'previous_miss_view_crops',1,'3 prior misses, overlapping four editorial frames/creator','fanstanza_prelaunch',[640,360],'Five views per prior miss; bounded shortlist no global top-k, no new decoder recovery, probability conditional not calibrated; no new independent frame.',ctc(a['ctc_miss']))
 # Separate explicit extractor for December phase diagnostic appended below.
 rows.extend(december(a['december_phase'],p['sources']['december_phase']))
 need(len({r['id'] for r in rows})==len(rows),'duplicate registry id')
 return rows
def select(rows,scope=None,family=None,qualification=None,id=None):
 return [r for r in rows if (not scope or r['query_scope']==scope) and (not family or r['metric_family']==family) and (qualification is None or r['qualified']==qualification) and (not id or r['id']==id)]
def output(rows,selected):
 return {'schema':'tftleopard-public-benchmark-registry-extension/1','scope':'versioned additive exact-pinned public aggregates; no pooling or qualification','total_indexed_records':len(rows),'new_result_records':len(rows)-11,'actual_current_live_records':sum(r['evidence_class']=='actual_current_live' for r in rows),'qualified_records':sum(r['qualified'] for r in rows),'records':selected,'cross_scope_ranking_or_pooling_performed':False}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--scope',choices=sorted(set(SCOPE.values())));p.add_argument('--metric-family',choices=FAMILIES);p.add_argument('--qualification',choices=('qualified','unqualified'));p.add_argument('--id');a=p.parse_args()
 try:
  pins=prior.parse((HERE/'PINNED-AGGREGATES.json').read_bytes());rows=make(a.root,pins)
  print(json.dumps(output(rows,select(rows,a.scope,a.metric_family,None if a.qualification is None else a.qualification=='qualified',a.id)),indent=2,allow_nan=False))
 except (ValueError,KeyError,TypeError,OSError) as e:p.error(str(e))
def december(d,pin):
 need(d['model_changed'] is False and d['frames']==4 and d['visible']==4 and d['hidden']==8,'unexpected December diagnostic scope')
 need(d['displayed_raster']==[1280,720] and 'Three uploader groups' in d['scope'],'unexpected source grouping')
 r=d['by_field']['phase.round_raw']
 hidden=sum(count(d['by_field'][k]['withheld_hidden']) for k in ('lobby.level','economy.gold'))
 need(hidden==d['hidden'],'hidden denominator mismatch')
 total=prior.hud(d['visible'],r['correct'],r.get('wrong',0),r['abstain'],d['hidden'],0)
 strata={}
 for k,v in d['separate_date_claim_strata'].items():
  n=sum(count(v.get(x,0)) for x in ('correct','wrong','abstain'));h=count(v['withheld_hidden'])
  strata[k]=prior.hud(n,v.get('correct',0),v.get('wrong',0),v['abstain'],h,0)
 need(sum(v['visible_fields'] for v in strata.values())==4 and sum(v['hidden_fields'] for v in strata.values())==8,'date strata denominator mismatch')
 arm={'frozen_native720_viewport_exact':{'role':'unchanged_research_route','hud':total,'date_claim_strata':strata,'timing':{'median_ms':num(d['elapsed_ms_four_calls']['median']),'max_ms':num(d['elapsed_ms_four_calls']['max']),'scope':'four calls, not warmed speed'}}}
 return [rec('december_phase_hud_static','hud_exact',4,'edited_static_previews',3,'three conservative uploader groups; one previously used elsewhere','december_phase',[1280,720],'Three exact publication date claims and one relative listing claim; neither verifies capture date/patch nor native current live game. Single reviewer, stage visible only and 8 hidden gold/level.',arm,pin)]
if __name__=='__main__':main()
