"""One offline entry point from authorized local rasters and reviewed packets.

Uses existing source-bound Atlas/annotation/scheduler/replay/candidate APIs;
no fetching, training or canonical inference. The private observation index
retains explicit PTS only where supplied and never copies skipped results.
"""
from __future__ import annotations
import argparse,copy,json,sys,os,re
from pathlib import Path
from collections import Counter
from annotation_review import Session,read_checked,consensus,sha,strict,digest,key
from annotation_panel_display import PacketSession,compare_display,review_ref
from timed_inference_scheduler import TimedInferenceScheduler,Policy
from shop_source_evidence import roi
from fast_shop_geometry import locate_fast
from panel_star_pip_candidate import candidate_pips
ROOT=Path(__file__).resolve().parent;SIDE=ROOT.parent/'still-evidence-atlas'
if str(SIDE)not in sys.path:sys.path.insert(0,str(SIDE))
from still_builder import Builder,ident
from still_contract import TABLES,VERSION,validate,canon
from still_store import build as build_db,read_db,export as export_db,counters
from selected_panel_evidence import export_selected_panel
SCHEMA='tftleopard-local-evidence-pipeline/1.0'

def checked_json(base,ref):return json.loads(read_checked(base,ref))
def private_json(path,value):
 raw=(json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'wb')as f:f.write(raw)
 return sha(raw)
def component_hash(file):return sha((ROOT/file).read_bytes())
def source_locator(s):return 'local-raster:'+s['sha256']

def merge_atlas(parts,private,label):
 """Strict ID merge; source-local still notes may be combined; no fact promotion."""
 out={'schema_version':VERSION,'release_id':ident('release',SCHEMA,label),'description':'Authorized local source evidence; no accepted machine identity or timeline. '+label,'scope':'private_diagnostic_only'if private else 'generated_fixture_only',**{t:[]for t in TABLES}};idx={t:{}for t in TABLES}
 for part in parts:
  validate(part)
  if part['scope']!=out['scope']:raise ValueError('component scope mismatch')
  for t in TABLES:
   for incoming in part[t]:
    row=copy.deepcopy(incoming);old=idx[t].get(row['id'])
    if old is None:idx[t][row['id']]=row;out[t].append(row);continue
    if old==row:continue
    if t!='stills':raise ValueError('conflicting component evidence row '+t)
    # Notes may differ by adapter. One unknown viewport and one explicitly
    # supplied viewport can coexist; contradictory non-null values reject.
    for k in row:
     if k=='note':continue
     if k=='viewport_xyxy_px':
      if old[k]is not None and row[k]is not None and old[k]!=row[k]:raise ValueError('conflicting viewport evidence')
      if old[k]is None:old[k]=row[k]
     elif old[k]!=row[k]:raise ValueError('conflicting source metadata '+k)
    if row['note']not in old['note'].split('\n'):old['note']+='\n'+row['note']
 seen={}
 for c in out['claims']:
  if c['status']!='known':continue
  if c['origin']=='machine_prediction'or c['field']in ('unit.identity','item.identity','shop.identity','item.holder_relation'):raise ValueError('accepted identity/ownership prohibited')
  k=(c['still_id'],c['subject_id'],c['field']);v=canon(c['value'])
  if k in seen and seen[k]!=v:raise ValueError('conflicting known source-local observation')
  seen[k]=v
 validate(out);return out

def base_atlas(s,private):
 b=Builder(private=private,label='Local source registered, no inferred observations');b.still(sha=s['sha256'],locator=source_locator(s),group_key=s['group_key'],width=s['native_size'][0],height=s['native_size'][1],verified=True,note='Source registered only; scene grouping and explicit PTS (if provided) are in separate observation index.');return b.finish()

def geometry_atlas(im,s,viewport,geo,private):
 b=Builder(private=private,label='Frozen shop geometry proposal, no identity/price inference');sid=b.still(sha=s['sha256'],locator=source_locator(s),group_key=s['group_key'],width=im.width,height=im.height,viewport=viewport,verified=True,note='Source-local standard shop profile geometry candidate only.');screen=b.subject(sid,'screen','source screen');context=b.evidence(sid,'source_context',source_locator(s),'Frozen native geometry routing: '+geo['status']+'; no verified shop occupancy or visibility.')
 config=sha(canon({'fast_geometry':component_hash('fast_shop_geometry.py'),'profile':component_hash('auto_shop_geometry.py'),'viewport':viewport}).encode());run=b.run('tftLeopard-shop-geometry-only','1.0',config);by={r['slot']:r for r in geo.get('slots',[])};slots=[]
 for i in range(5):
  sub=b.subject(sid,'shop_slot','proposed-slot-'+str(i),screen);g=by.get(i);ge=None;ev=context;ca=[]
  if g is not None:
   boxes=[g['art'],g['name'],g['price']]+g['icons'];whole=[min(x[0]for x in boxes),min(x[1]for x in boxes),max(x[2]for x in boxes),max(x[3]for x in boxes)];ge={'slot':roi(im,whole),'art':roi(im,g['art']),'name_region':roi(im,g['name']),'price_region':roi(im,g['price']),'trait_regions':[roi(im,z)for z in g['icons']]};q=ge['slot'];ev=b.evidence(sid,'visible_pixels',source_locator(s),'Unverified standard slot region candidate.',q['bbox_xyxy_px'],q['roi_sha256'],'raw_rgb');ca=[{'value':q['bbox_xyxy_px'],'score_kind':'rank_only'}]
  b.claim(sid,sub,'geometry.shop_slot','machine_prediction','unknown','machine_only',run=run,note='Unconfirmed geometry only.',evidence=[ev],candidates=ca)
  b.claim(sid,sub,'shop.identity','machine_prediction','unknown','machine_only',run=run,note='Identity not attempted by geometry-only route.',evidence=[ev]);b.claim(sid,sub,'slot.occupied','machine_prediction','unknown','machine_only',run=run,note='Occupancy not established.',evidence=[ev])
  slots.append({'slot':i,'geometry':ge,'identity_candidate':None,'canonical_id':None,'occupancy':'unknown','price_candidate':None,'price_status':'not_attempted_geometry_only'})
 return b.finish(),{'source_sha256':s['sha256'],'native_size':s['native_size'],'layout_status':geo['status'],'component_sha256':component_hash('fast_shop_geometry.py'),'slots':slots,'ownership':None,'capture_patch':None,'machine_only':True}

def review_packet(session,s,request):
 dp=request['display_packet'];br=request['base_reviews']
 if dp is not None and br is not None:raise ValueError('choose display packet or base review pair, not both')
 if dp is not None:
  p=checked_json(session.base,dp);refs=p.get('review_input_refs');strict(refs,('left_base','left_display','right_base','right_display'));paths=[]
  for k in ('left_base','left_display','right_base','right_display'):
   q=refs[k];strict(q,('file','sha256'));path=(session.base/q['file']).resolve()
   if review_ref(session,path,q['sha256'])!=q:raise ValueError('display input ref mismatch')
   paths.append(path)
  if p!=compare_display(session,*paths,p['locale'])or p['source']!=s or p['locale']!=request['locale']:raise ValueError('display packet not exact source/locale consensus')
  return {'status':'revalidated_display_consensus','packet_sha256':dp['sha256'],'review_document_sha256':p['base_review_sha256'],'display_document_sha256':p['display_review_sha256'],'base_discrepancies':p['base_discrepancies'],'display_discrepancies':p['display_discrepancies'],'relation_consensus_status':p['relation_consensus_status'],'selected':p['selected_panel_evidence_record'],'panel':p['panel1280_review'],'palette_panel':p['palette_query_panel_review'],'bodies':p['palette_query_body_proposals'],'header':p['header'],'display':p['equipment_display']}
 if br is not None:
  if not isinstance(br,list)or len(br)!=2:raise ValueError('two review refs required')
  paths=[]
  for q in br:
   checked_json(session.base,q);paths.append(session.base/q['file'])
  p=consensus(session,*paths)
  if p['source']!=s or p['review_document_sha256']!=[q['sha256']for q in br]:raise ValueError('base review source/hash mismatch')
  return {'status':'revalidated_base_consensus','packet_sha256':None,'review_document_sha256':p['review_document_sha256'],'display_document_sha256':[],'base_discrepancies':p['discrepancies'],'display_discrepancies':[],'relation_consensus_status':p['relation_consensus_status'],'selected':p['selected_panel_evidence_record'],'panel':None,'palette_panel':p['palette_query_panel_review'],'bodies':p['palette_query_body_proposals'],'header':None,'display':None}
 return {'status':'no_independent_review','packet_sha256':None,'review_document_sha256':[],'display_document_sha256':[],'base_discrepancies':[],'display_discrepancies':[],'relation_consensus_status':'unknown','selected':None,'panel':None,'palette_panel':None,'bodies':[],'header':None,'display':None}

def module(status,result=None,executed=False):return {'status':status,'actual_candidate_execution':executed,'result':result,'canonical_identity':None,'owner':None}
class Engines:
 def __init__(self):self.shop=None;self.panel=None;self.palette=None;self.errors={}
 def obtain(self,k):
  if k in self.errors:return None
  old=getattr(self,k)
  if old is not None:return old
  try:
   if k=='shop':
    from shop_source_evidence import NativeShopRouter
    old=NativeShopRouter()
   elif k=='panel':
    from selected_panel_literal_candidate import PanelLiteral
    old=PanelLiteral()
   else:
    from palette_target_query import PaletteTargetQuery
    old=PaletteTargetQuery()
  except (FileNotFoundError,OSError,ImportError,RuntimeError) as exc:
   self.errors[k]=type(exc).__name__;return None
  setattr(self,k,old);return old
 def close(self):
  for k in ('shop','panel'):
   v=getattr(self,k)
   if v is not None:v.close()

def shop_route(im,s,path,r,private,engines):
 mode=r['shop_mode'];viewport=r['viewport'];layout=r['shop_layout_hint']
 if mode=='none':return module('not_requested'),None
 if viewport is not None:roi(im,viewport)
 if layout=='unsupported_windowed'or (viewport is not None and viewport!=[0,0,im.width,im.height])or im.size not in ((1280,720),(640,360)):
  return module('not_attempted_unsupported_native_or_windowed_layout'),None
 if mode=='geometry_only':
  geo=locate_fast(im);a,result=geometry_atlas(im,s,viewport,geo,private);return module('machine_geometry_candidate_only',result,True),a
 # Full reference art and OCR must be opted in and locally available. The
 # generated fixture path never labels an external reference as synthetic.
 if not private:return module('withheld_reference_model_on_generated_fixture_scope'),None
 eng=engines.obtain('shop')
 if eng is None:return module('withheld_local_reference_or_runtime_unavailable'),None
 from shop_source_evidence import atlas_export
 rec=eng.run(path,s['sha256'],group_key=s['group_key'],locator=source_locator(s),all_prices=mode=='all_prices',viewport=viewport,layout_hint=layout);return module('machine_shop_candidates_only',rec,True),atlas_export(rec,path,private=private)

def panel_route(im,s,path,r,review,private,engines):
 want=r['panel_mode'];p=review['panel']
 if want=='none':return module('not_requested')
 if p is None:return module('not_attempted_no_exact_native1280_display_review')
 if want=='pips_only':
  if p['header_visibility']!='complete_visible':return module('not_attempted_header_not_fully_reviewed')
  out=candidate_pips(im,s['sha256'],p)
  if out['verified_count']or out['unit_star_tier']is not None:raise ValueError('unsafe header promotion')
  return module('machine_visible_pip_candidate_only',out|{'component_sha256':component_hash('panel_star_pip_candidate.py')},True)
 if not private:return module('withheld_reference_model_on_generated_fixture_scope')
 eng=engines.obtain('panel')
 if eng is None:return module('withheld_local_reference_or_runtime_unavailable')
 from panel1280_source_contract import run_source
 out=run_source(path,s['sha256'],p,r['locale'],eng,[],False)
 return module('machine_panel_candidates_with_reviewed_display_only',out|{'source_contract_sha256':component_hash('panel1280_source_contract.py')},True)

def palette_route(s,path,r,review,private,engines):
 if not r['palette_requested']:return module('not_requested')
 if review['palette_panel']is None or not review['bodies']:return module('not_attempted_no_reviewed_literal_or_body_proposals')
 if not private:return module('withheld_reference_palette_on_generated_fixture_scope')
 eng=engines.obtain('palette')
 if eng is None:return module('withheld_local_reference_or_runtime_unavailable')
 out=eng.rank(path,s['sha256'],locale=r['locale'],group_key=s['group_key'],panel_review=review['palette_panel'],body_proposals=review['bodies'])
 return module('target_relative_rank_only_no_identity',out|{'component_sha256':component_hash('palette_target_query.py'),'reference_gallery_sha256':eng.gallery_sha256},True)

def _replay_projection(base,ref,sources,private):
 if ref is None:return {}
 from offline_panel_replay import Replay
 manifest=checked_json(base,ref)
 if (manifest.get('asset',{}).get('kind')=='generated_fixture_sequence')!=(not private):raise ValueError('replay source scope mismatch')
 rows=Replay(manifest,base).replay();out={}
 for r in rows:
  # This adapter requires explicit source identity/PTS match to the annotation
  # manifest. Untimed source matching is allowed only when there is one row.
  candidates=[s for s in sources if s['sha256']==r['source_sha256']and ((s['timing']is None and r['pts']is None)or (s['timing']is not None and s['timing']['pts']==r['pts']and s['timing']['time_base']==r['time_base']and s['timing']['asset_sha256']==r['asset_sha256']and s['timing']['timestamp_index_sha256']==r['timestamp_evidence_sha256']))]
  if len(candidates)!=1 or candidates[0]['source_id']in out:raise ValueError('replay sample not uniquely bound to exact source/time row')
  z=copy.deepcopy(r);rh=z.pop('record_sha256');z['source_replay_record_sha256']=rh
  # Keep reviewed literal/track hypotheses but no accepted canonical assignment
  # even if the underlying replay did a manual exact-patch lookup.
  for b in z['body_outcomes']:
   if b.get('canonical_id')is not None:
    b['reviewed_reference_lookup_candidate']=b['canonical_id'];b['status']='reviewed_literal_reference_hypothesis'
   b['canonical_id']=None;b['assignment_verified']=False
  z['scope']='Projection of existing source-bound replay; literal and candidate hypotheses only. No accepted canonical ID, trajectory interpolation or extra timestamps.';z['projection_sha256']=sha(canon(z).encode());out[candidates[0]['source_id']]=z
 return out

def run(base,config_ref,outdir):
 base=Path(base).resolve();config=checked_json(base,config_ref);strict(config,('schema_version','source_scope','source_manifest','frames','sequence','replay_manifest'))
 if config['schema_version']!=SCHEMA or config['source_scope']not in ('generated_fixture_only','authorized_local_private_analysis'):raise ValueError('explicit local source authorization scope required')
 private=config['source_scope']=='authorized_local_private_analysis';m=config['source_manifest'];checked_json(base,m);session=PacketSession(base,base/m['file'])
 if session.manifest_sha256!=m['sha256']:raise ValueError('source manifest digest mismatch')
 reqs=config['frames'];seen=set();meta=[]
 if not isinstance(reqs,list)or not reqs:raise ValueError('at least one source request required')
 for r in reqs:
  strict(r,('source_id','locale','base_reviews','display_packet','shop_mode','shop_layout_hint','viewport','panel_mode','palette_requested'))
  k=r['source_id']
  if not key(k)or k in seen or k not in session.sources or not isinstance(r['locale'],str)or not re.fullmatch('[a-z]{2}_[A-Z]{2}',r['locale'])or r['shop_mode']not in ('none','geometry_only','identity_only','all_prices')or r['shop_layout_hint']not in ('auto','unsupported_windowed')or r['panel_mode']not in ('none','pips_only','guarded1280')or type(r['palette_requested'])is not bool:raise ValueError('invalid source/module request')
  seen.add(k);_,_,s=session.frame(k);meta.append(s)
  if s['timing'] is not None:
   if (s['timing']['basis']=='generated_fixture_pts')!= (not private):raise ValueError('generated/authorized local scope mismatch with source time basis')
 seq=config['sequence'];scheduler=None;seq_map={}
 if seq is not None:
  strict(seq,('asset','index','ordered_source_ids'));order=seq['ordered_source_ids']
  if not isinstance(order,list)or not order or len(set(order))!=len(order)or [r['source_id']for r in reqs if r['source_id']in set(order)]!=order:raise ValueError('sequence must match requested exact source order')
  scheduler=TimedInferenceScheduler(base,seq['asset'],seq['index'],Policy());by={s['source_id']:s for s in meta};params={canon({k:r[k]for k in ('shop_mode','shop_layout_hint','viewport')})for r in reqs if r['source_id']in order}
  if len(order)!=len(scheduler.rows)or len(params)!=1:raise ValueError('scheduled shop route must be uniform across indexed sequence')
  for k,t in zip(order,scheduler.rows):
   s=by[k];tim=s['timing']
   if tim is None or tim['frame_id']!=t['frame_id']or tim['asset_sha256']!=seq['asset']['sha256']or tim['timestamp_index_sha256']!=seq['index']['sha256']or tim['pts']!=t['pts']or tim['time_base']!=t['time_base']or s['sha256']!=t['source_sha256']or s['native_size']!=t['frame_size']:raise ValueError('schedule/annotation exact asset/raster/time mismatch')
   seq_map[k]=t['frame_id']
 replay=_replay_projection(base,config['replay_manifest'],meta,private)
 outdir=Path(outdir).resolve()
 if base not in outdir.parents:raise ValueError('output must be inside authorized local base')
 outdir.mkdir(mode=0o700,parents=False,exist_ok=False);incomplete=outdir/'INCOMPLETE';incomplete.write_text('Local pipeline not yet validated. Do not consume output until this marker is removed.\n');artdir=outdir/'scheduler-artifacts';artdir.mkdir(mode=0o700)
 parts=[];obs=[];engine=Engines()
 try:
  for r,s in zip(reqs,meta):
   k=s['source_id'];im,_,again=session.frame(k)
   if s!=again:raise ValueError('source metadata drift')
   path=base/session.sources[k]['file'];review=review_packet(session,s,r);selected=review.pop('selected');graph=None;frame_parts=[]
   if selected is not None:
    a,graph=export_selected_panel(path,s['sha256'],selected,locator=source_locator(s),group_key=s['group_key'],private=private);frame_parts.append(a)
   scheduled=None
   if k in seq_map:scheduled=scheduler.step(seq_map[k])
   if scheduled is not None and scheduled['decision']!='run_inference':shop=module('not_executed_scheduler_exact_repeat')
   else:
    shop,a=shop_route(im,s,path,r,private,engine)
    if a is not None:frame_parts.append(a)
    if scheduled is not None:
     fid=scheduled['frame_id']
     if shop['actual_candidate_execution']:
      artifact={z:scheduled[z]for z in ('frame_id','source_sha256','raster_rgb_sha256','timestamp_index_sha256')};artifact.update(inference_completed=True,component='stateless_shop_route_only',candidate_result=shop)
      p=artdir/(k+'.json');h=private_json(p,artifact);scheduler.confirm_inference(fid,{'file':str(p.relative_to(base)),'sha256':h});scheduled['confirmed_actual_shop_artifact_sha256']=h;scheduled['confirmed_actual_shop_artifact_file']=str(p.relative_to(outdir))
     else:scheduler.fail_inference(fid)
   # Review-gated components always consider the current review row, even
   # when stateless shop calculation skipped an exact raster duplicate.
   panel=panel_route(im,s,path,r,review,private,engine);palette=palette_route(s,path,r,review,private,engine)
   if not frame_parts:frame_parts.append(base_atlas(s,private))
   parts.extend(frame_parts)
   obs.append({'source':s,'source_manifest_sha256':session.manifest_sha256,'source_scope':config['source_scope'],'review':{'status':review['status'],'packet_sha256':review['packet_sha256'],'review_document_sha256':review['review_document_sha256'],'display_document_sha256':review['display_document_sha256'],'reviewed_literal_query':review['palette_panel'],'reviewed_body_proposals':review['bodies'],'base_discrepancies':review['base_discrepancies'],'display_discrepancies':review['display_discrepancies'],'relation_consensus_status':review['relation_consensus_status'],'reviewed_header':review['header'],'reviewed_display':review['display'],'selected_visual_graph':graph},'modules':{'shop':shop,'panel':panel,'palette':palette},'timed_shop_schedule':scheduled,'replay_projection':replay.get(k),'atlas_still_id':ident('still',s['sha256']),'canonical_identity':None,'owner':None,'deployment':None,'interpolated':False})
   session.clear_cache()
 finally:engine.close()
 release=merge_atlas(parts,private,config_ref['sha256'])
 if private:
  # Existing adapter default is static_preview; a locally authorized raster
  # has no verified capture/preview classification. Keep it explicitly unknown.
  for still in release['stills']:still['image_kind']='unknown';still['note']+='\nAuthorized local raster; capture/preview provenance not inferred.'
  validate(release)
 release_path=outdir/'atlas-stills.json';rh=private_json(release_path,release);database=outdir/'atlas-stills.sqlite';build_info=build_db(release,database,private);verify=read_db(database,private)
 if verify!=release:raise ValueError('Atlas SQLite roundtrip mismatch')
 export_db(verify,outdir/'atlas-claims.jsonl',private);counts=counters(verify);summary={'schema_version':SCHEMA,'config_sha256':config_ref['sha256'],'source_manifest_sha256':session.manifest_sha256,'source_scope':config['source_scope'],'source_rows':len(obs),'exact_unique_rasters':len({s['sha256']for s in meta}),'declared_source_groups':len({s['group_key']for s in meta}),'declared_scenes':len({(s['group_key'],s['scene_key'])for s in meta}),'explicit_pts_rows':sum(s['timing']is not None for s in meta),'unknown_time_rows':sum(s['timing']is None for s in meta),'actual_candidate_executions':dict(Counter(k for r in obs for k,m in r['modules'].items()if m['actual_candidate_execution'])),'module_status_counts':{k:dict(Counter(r['modules'][k]['status']for r in obs))for k in ('shop','panel','palette')},'schedule_decisions':dict(Counter(r['timed_shop_schedule']['decision']for r in obs if r['timed_shop_schedule']is not None)),'replay_projection_rows':len(replay),'atlas_claims':len(verify['claims']),'known_machine_facts':counts['known_machine_facts'],'trusted_canonical_assignments':0,'atlas_release_file_sha256':rh,'atlas_database_sha256':build_info['database_sha256'],'scope_note':'Local source-bound review/candidate integration. Declared groups/scenes, not independent match counts. Atlas remains still-only, explicit PTS kept in observation index. No training, source media embedded, auto identity or temporal accuracy claim.'}
 index={'schema_version':SCHEMA,'summary':summary,'observations':obs,'atlas':{'release_file':'atlas-stills.json','database_file':'atlas-stills.sqlite','claim_jsonl_file':'atlas-claims.jsonl','release_sha256':rh,'database_sha256':build_info['database_sha256']}}
 ih=private_json(outdir/'observations.json',index);summary=summary|{'observation_index_sha256':ih};private_json(outdir/'summary.json',summary)
 if private:
  for f in (release_path,database,outdir/'atlas-claims.jsonl',outdir/'observations.json',outdir/'summary.json'):os.chmod(f,0o600)
 incomplete.unlink();return summary

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True,type=Path);p.add_argument('--config',required=True,type=Path);p.add_argument('--config-sha256',required=True);p.add_argument('--out',required=True,type=Path);x=p.parse_args();base=x.base.resolve();config=x.config.resolve()
 if base not in config.parents or not digest(x.config_sha256):p.error('exact config SHA and path under base required')
 print(json.dumps(run(base,{'file':str(config.relative_to(base)),'sha256':x.config_sha256},x.out),indent=2))
if __name__=='__main__':main()
