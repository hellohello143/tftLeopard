"""Engineering-only bridge for already reviewed, private retained still evidence.

No new acquisition or labels; no source IDs embedded in this module. Historical
adjudicated records remain separate from raw two-review consensus. The worker
executes pinned local HUD candidates only in dedicated processes. Final source
merge remains retrospective, candidate-only and rejects duplicated known facts.
"""
from __future__ import annotations
import argparse,copy,importlib.util,io,json,os,re,sys
from pathlib import Path
from PIL import Image
from annotation_review import read_checked,sha,strict,digest
from local_evidence_pipeline import ROOT,source_locator,merge_atlas,private_json
from shop_source_evidence import roi
from still_builder import Builder
from still_contract import validate,canon,safe_value
from still_store import read_db,build as build_db,export as export_db,counters
from selected_panel_evidence import export_selected_panel
HUD={'native1280':('native720_stage_track_fallback.py','09779cf1f2018b0ec8c2fd01988f7bfd5c4d941344ead069f1b2501a185ee71c',(1280,720)), 'native640':('lowres_stage_track_candidate.py','d69593ddb8fcb8abb64112a5148c703cbef02e3060e978a8ecec0000ca30b448',(640,360))}
FIELDS=('phase.round_raw','lobby.level','economy.gold')

def run_hud_worker(base,request_ref,policy):
 base=Path(base).resolve();request=json.loads(read_checked(base,request_ref));strict(request,('scope','rows'))
 if request['scope']!='previously_reviewed_retained_private_diagnostic_only' or not isinstance(request['rows'],list)or not request['rows']:raise ValueError('private retained diagnostic scope required')
 file,h,dims=HUD[policy];p=ROOT.parents[1]/'tft-public-footage/native-direct'/file
 if sha(p.read_bytes())!=h:raise ValueError('frozen HUD predictor hash mismatch')
 sys.path.insert(0,str(p.parent));spec=importlib.util.spec_from_file_location('retained_diagnostic_hud_worker',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);predict=mod.configure();out=[]
 for row in request['rows']:
  strict(row,('file','source_sha256','native_size','source_id','group_key','source_scope','timestamp'))
  if row['source_scope']!='previously_reviewed_retained_private_diagnostic_only'or row['timestamp']is not None or tuple(row['native_size'])!=dims:raise ValueError('untimed prior diagnostic raster only')
  raw=read_checked(base,{'file':row['file'],'sha256':row['source_sha256']});im=Image.open(io.BytesIO(raw)).convert('RGB')
  if im.size!=dims:raise ValueError('actual native raster mismatch')
  z=predict(im)
  if z.get('game_state')is not None:raise ValueError('unexpected accepted HUD state')
  fields={}
  for f in FIELDS:
   q=z['fields'][f];v=q.get('value');b=q.get('roi');ev=roi(im,b)if b is not None else None
   if v is not None and (ev is None or not safe_value(f,v)):raise ValueError('unbound/invalid HUD candidate')
   if q.get('accepted_game_state')is not None:raise ValueError('unsafe HUD promotion')
   fields[f]={'candidate_value':v,'source_roi':ev,'candidate_reason':q.get('reason','unknown'),'candidate_status':'machine_candidate'if v is not None else 'unknown','accepted_value':None,'attempt_count':sum(bool(a.get('attempted'))for a in q.get('attempts',[]))}
  out.append({'source_id':row['source_id'],'source_sha256':row['source_sha256'],'native_size':row['native_size'],'group_key':row['group_key'],'source_raster_rgb_sha256':sha(im.tobytes()),'predictor_sha256':h,'predictor_policy':policy,'status':z.get('status'),'fields':fields,'accepted_game_state':None,'timestamp':None,'scope':'Frozen actual HUD candidate engineering rerun on prior local diagnostic only, not scored.'})
 if sha(p.read_bytes())!=h:raise ValueError('predictor changed')
 return {'scope':'prior local diagnostic engineering rerun, no accuracy','request_sha256':request_ref['sha256'],'rows':out}

def hud_atlas(im,s,record,hidden_fields=(),manual_review_sha=None):
 if record['source_sha256']!=s['sha256']or record['source_raster_rgb_sha256']!=sha(im.tobytes())or record['native_size']!=s['native_size']or record['group_key']!=s['group_key']or record['timestamp']is not None or record['accepted_game_state']is not None or s['timing']is not None:raise ValueError('HUD record not exact untimed source')
 p=HUD[record['predictor_policy']]
 if record['predictor_sha256']!=p[1]:raise ValueError('unpinned HUD candidate')
 if any(f not in FIELDS for f in hidden_fields)or (hidden_fields and not digest(manual_review_sha)):raise ValueError('hidden fields need existing manual review digest')
 b=Builder(private=True,label='Retained diagnostic HUD candidate integration');sid=b.still(sha=s['sha256'],locator=source_locator(s),group_key=s['group_key'],width=im.width,height=im.height,image_kind='unknown',verified=True,note='Retained untimed raster, original prior source-review scope; no capture patch or media rights inferred.');screen=b.subject(sid,'screen','source screen');run=b.run('retained-frozen-HUD-candidate',record['predictor_policy'],record['predictor_sha256']);context=b.evidence(sid,'source_context',source_locator(s),'Frozen HUD candidate only; unknown values not repaired.')
 for f in FIELDS:
  q=record['fields'][f];sub=b.subject(sid,'hud_field',f,screen);value=q['candidate_value'];ev=q['source_roi'];ev_id=context
  if ev is not None:
   if roi(im,ev['bbox_xyxy_px'])!=ev:raise ValueError('HUD exact ROI hash mismatch')
   ev_id=b.evidence(sid,'visible_pixels',source_locator(s),'Frozen machine token candidate ROI, not a reviewed HUD fact.',ev['bbox_xyxy_px'],ev['roi_sha256'],'raw_rgb')
  if q.get('accepted_value')is not None or value is not None and (ev is None or not safe_value(f,value)):raise ValueError('HUD automatic fact or invalid unbound token')
  b.claim(sid,sub,f,'machine_prediction','unknown','machine_only',run=run,note='Retained frozen candidate; no canonical accept. '+str(q['candidate_reason']),evidence=[ev_id],candidates=[{'value':value,'score_kind':'rank_only'}]if value is not None else [])
  if f in hidden_fields:
   # Explicit old reviewed hidden status requires no guessed token bbox and
   # remains separate from any machine candidate. No visible values re-labelled.
   ev=b.evidence(sid,'review_note','local-review-sha:'+manual_review_sha,'Existing source-only two-review own-HUD field not visible; no truth reconstruction.')
   b.claim(sid,sub,f,'manual_label','not_visible','unknown',reviewer='retained-source-review-consensus',note='Previously reviewed hidden own HUD; not a fresh annotation.',evidence=[ev])
 return b.finish()

def historical_selected_atlas(path,s,record,review_sha):
 if not digest(review_sha)or s['timing']is not None or record.get('timestamp')is not None or record.get('source_sha256')!=s['sha256']or record.get('native_size')!=s['native_size']:raise ValueError('prior adjudicated exact untimed record required')
 atlas,graph=export_selected_panel(path,s['sha256'],record,locator=source_locator(s),group_key=s['group_key'],private=True)
 for t in atlas['stills']:t['image_kind']='unknown';t['note']+='\nHistoric reviewed association retained separately, review SHA '+review_sha+'; no fresh annotation.'
 validate(atlas)
 return atlas,{'source_sha256':s['sha256'],'historical_review_sha256':review_sha,'graph':graph,'scope':'Previously adjudicated source-local visible evidence only, distinct from stricter fresh two-review ROI agreement; no canonical identity/owner or new label.'}

def finish_retained(core_dir,supplements,outdir):
 core_dir=Path(core_dir);outdir=Path(outdir)
 if (core_dir/'INCOMPLETE').exists():raise ValueError('core pipeline incomplete')
 core=json.loads((core_dir/'observations.json').read_text());core_db=read_db(core_dir/'atlas-stills.sqlite',private=True)
 if core['summary']['source_scope']!='authorized_local_private_analysis'or core['atlas']['database_sha256']!=sha((core_dir/'atlas-stills.sqlite').read_bytes()):raise ValueError('unexpected core private release')
 sources={r['source']['sha256']:r['source']for r in core['observations']}
 if len(sources)!=len(core['observations'])or any(s['timing']is not None for s in sources.values()):raise ValueError('distinct untimed retained stills only')
 parts=[core_db];attached={};known=set((c['still_id'],c['subject_id'],c['field'])for c in core_db['claims']if c['status']=='known')
 for h,x in supplements.items():
  if h not in sources or h in attached:raise ValueError('unknown/duplicate supplemented raster')
  for a in x['atlas_parts']:
   validate(a);still_sources={t['source_id']:t for t in a['stills']};ss=[t for t in a['sources']if t['id']in still_sources]
   if len(ss)!=1 or ss[0]['sha256']!=h:raise ValueError('cross-source historical/HUD component')
   for c in a['claims']:
    if c['status']=='known':
     k=(c['still_id'],c['subject_id'],c['field'])
     if k in known:raise ValueError('duplicate known claim from historic/current components')
     known.add(k)
   parts.append(a)
  attached[h]=x['review_projection']
  for r in core['observations']:
   if r['source']['sha256']==h:r['retained_prior_diagnostic']=x['review_projection']
 release=merge_atlas(parts,True,core['summary']['config_sha256']+'-retained-engineering');outdir.mkdir(mode=0o700,parents=False,exist_ok=False);marker=outdir/'INCOMPLETE';marker.write_text('Do not consume incomplete local evidence.\n');rh=private_json(outdir/'atlas-stills.json',release);info=build_db(release,outdir/'atlas-stills.sqlite',True);check=read_db(outdir/'atlas-stills.sqlite',True)
 if check!=release:raise ValueError('retained SQLite roundtrip mismatch')
 export_db(check,outdir/'atlas-claims.jsonl',True);n=counters(check);core['atlas']={'release_file':'atlas-stills.json','database_file':'atlas-stills.sqlite','claim_jsonl_file':'atlas-claims.jsonl','release_sha256':rh,'database_sha256':info['database_sha256']};core['summary']={'scope':'Retained private diagnostic static engineering rerun only, prior review provenance separate; no new score/training or canonical promotion.','source_stills':len(sources),'explicit_pts_rows':0,'known_machine_facts':n['known_machine_facts'],'atlas_claims':len(check['claims']),'known_manual_label_count':n['reviewed_known_labels'],'trusted_canonical_assignments':0,'component_release_sha256':rh,'database_sha256':info['database_sha256'],'core_observation_sha256':sha((core_dir/'observations.json').read_bytes())};private_json(outdir/'observations.json',core);private_json(outdir/'summary.json',core['summary']);marker.unlink();return core['summary'],check

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--request',required=True,type=Path);p.add_argument('--request-sha256',required=True);p.add_argument('--policy',required=True,choices=tuple(HUD));p.add_argument('--out',required=True,type=Path);x=p.parse_args();base=x.base.resolve();out=x.out.resolve();r=x.request.resolve()
 if base not in out.parents or base not in r.parents:raise ValueError('private base required')
 d=run_hud_worker(base,{'file':str(r.relative_to(base)),'sha256':x.request_sha256},x.policy);print(json.dumps({'rows':len(d['rows']),'output_sha256':private_json(out,d)}))
if __name__=='__main__':main()
