"""Generated original raster fixture; actual frozen local geometry/pip execution.
No external reference model, no video/media acquisition, no actual gameplay.
"""
import argparse,json,tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,PngImagePlugin
from annotation_review import SCHEMA as ANNOTATION,write_exclusive
from annotation_panel_display import PacketSession,validate_display,compare_display
from timed_inference_scheduler import SCHEMA as TIME
from offline_panel_replay import SCHEMA as REPLAY
from panel_star_pip_candidate import star_template
from local_evidence_pipeline import SCHEMA,run,sha
from still_store import read_db

def save_ref(base,name,obj):
 p=base/name;p.write_text(json.dumps(obj,sort_keys=True));return {'file':name,'sha256':sha(p.read_bytes())}
def fixture(base):
 base=Path(base);asset=save_ref(base,'generated-asset.json',{'scope':'original procedural raster sequence'})|{'kind':'generated_fixture_sequence'}
 im=Image.new('RGB',(1280,720),(28,35,40));d=ImageDraw.Draw(im);d.rectangle((1114,119,1278,550),fill=(55,45,75));d.text((1125,235),'Sona',fill='white');d.rectangle((400,300,430,350),fill=(80,180,100));d.rectangle((1130,357,1174,402),outline='gray');d.rectangle((1178,357,1222,402),outline='gray');d.rectangle((1226,357,1270,402),outline='gray')
 for x in (1190,1205):
  a=Image.fromarray(np.uint8(star_template(9)*255));im.paste((230,240,250),(x-6,124),a)
 im2=im.copy();im2.putpixel((20,20),(100,100,100));still=Image.new('RGB',(100,80),(80,70,60));raws=[];images=[im,im,im2,still]
 for i,x in enumerate(images):
  p=base/f'frame{i}.png';md=PngImagePlugin.PngInfo();md.add_text('fixture',str(i));x.save(p,pnginfo=md);raws.append({'file':p.name,'sha256':sha(p.read_bytes())})
 index_rows=[];previous=None
 for i in range(3):
  h=raws[i]['sha256'];c={'segment_id':'generated-scene','camera_id':'generated-camera','view':'own','phase':'planning','reviewed':True,'reviewer_id':'fixture'};r={'frame_id':f't{i}','source_sha256':h,'file':raws[i]['file'],'frame_size':[1280,720],'pts':i,'time_base':[1,10],'timestamp_reviewed':True,'timestamp_reviewer_id':'fixture','reviewed':True,'reviewer_id':'fixture','context':c,'critical_rois':[]}
  if previous is not None:r['interval']={'reviewed':True,'reviewer_id':'fixture','state':'cut'if i==2 else 'clear','previous_frame_id':f't{i-1}','previous_source_sha256':previous,'camera_cut':i==2}
  index_rows.append(r);previous=h
 idx=save_ref(base,'timestamp-index.json',{'schema_version':TIME,'asset_sha256':asset['sha256'],'basis':'generated_fixture_pts','rows':index_rows})
 sources=[]
 for i,(ref,x)in enumerate(zip(raws,images)):
  sources.append({'source_id':f's{i}',**ref,'native_size':list(x.size),'group_key':'generated-sequence'if i<3 else 'generated-still','scene_key':'same-scene'if i<2 else 'second-scene'if i==2 else 'untimed-scene','same_scene_upgrade_of':None,'timing':{'asset':asset,'index':idx,'frame_id':f't{i}'}if i<3 else None})
 m=save_ref(base,'sources.json',{'schema_version':ANNOTATION,'sources':sources});session=PacketSession(base,base/m['file']);base_refs=[];display_refs=[]
 for j in (1,2):
  d={'panel':{'visibility':'visible','bbox_xyxy_px':[1114,119,1280,550],'name':{'visibility':'visible','bbox_xyxy_px':[1125,230,1180,250],'literal':'Sona'}},'bodies':[{'body_id':f'body-{j}','role':'plausible_unit_body','visibility':'visible','bbox_xyxy_px':[400,300,432,352]}],'relation':{'status':'direct_visible_selection','body_id':f'body-{j}','evidence_bbox_xyxy_px':[400,340,432,355],'competing_target_unresolved':False,'note':'Generated fixture assertion, not gameplay'}}
  bp=base/f'base-review-{j}.json';write_exclusive(bp,session.review('s0',f'fixture-reviewer-{j}',d));base_refs.append(bp)
  draft={'header':{'visibility':'visible','bbox_xyxy_px':[1160,119,1234,146],'visible_pip_count':2},'slot_layout':{'expected_visible_slot_indices':[0,1,2],'complete_expected_layout_reviewed':True},'slots':[{'slot':i,'visibility':'visible_empty_slot','bbox_xyxy_px':[1130+48*i,357,1174+48*i,402]}for i in range(3)]};dp=base/f'display-{j}.json';write_exclusive(dp,validate_display(session,bp,draft));display_refs.append(dp)
 packet=compare_display(session,base_refs[0],display_refs[0],base_refs[1],display_refs[1],'en_US');pp=base/'packet.json';ph=write_exclusive(pp,packet)
 # Explicit PTS replay fixture with separately supplied reviewed geometry; the
 # orchestrator projects legacy direct-reference mapping as hypothesis only.
 frames=[];previous=None
 for i,x in enumerate(images[:3]):
  h=raws[i]['sha256'];c={'source_sha256':h,'reviewed':True,'reviewer_id':'fixture'};patch=save_ref(base,f'patch-review{i}.json',c|{'patch':'19.2'});ctx=c|{'view':'own','phase':'planning','viewed_owner_id':'fixture-owner','camera_id':'generated-camera','segment_id':'generated-scene','stage':'3-1','patch_evidence':patch};interval=c|{'previous_source_sha256':previous,'clear_continuity':i!=2,'camera_cut':i==2,'roster_change':False};body_box=[400,300,432,352];body=c|{'crop_rgb_sha256':sha(x.crop(body_box).tobytes()),'visible':True,'owner_id':'fixture-owner'};anchors=[]
  if i==0:
   n=[1125,230,1180,250];a=[400,340,432,355];anchors=[c|{'body_id':'x','printed_name':'Sona','printed_name_verified':True,'association_verified':True,'association_kind':'unambiguous_visible_selection','name_bbox':n,'name_roi_sha256':sha(x.crop(n).tobytes()),'association_bbox':a,'association_roi_sha256':sha(x.crop(a).tobytes())}]
  geo={'source_sha256':h,'frame_size':[1280,720],'view':'own','phase':'planning','calibration_status':'accepted','owner_alignment':'near_same_as_screen','positions':[{'observation_id':'x','status':'reviewed_point_mapped_under_calibration','anchor_kind':'reviewed_contact','point_status':'reviewed_source_pixel','deployment_rc':[0,1],'cell':{'region':'board'},'board_plane_xy':[1.,0.],'board_plane_error_bound':.02,'bbox_xyxy_px':body_box}]};rev={'source_sha256':h,'frame_size':[1280,720],'context':ctx,'interval':interval,'body_reviews':{'x':body},'selection_reviews':anchors};frames.append({'raster':raws[i],'native_size':[1280,720],'review':save_ref(base,f'replay-review{i}.json',rev),'geometry':save_ref(base,f'geometry{i}.json',geo)});previous=h
 replay=save_ref(base,'replay.json',{'schema_version':REPLAY,'asset':asset,'locale':'en_US','frames':frames,'timestamp_index':idx})
 requests=[]
 for i in range(4):requests.append({'source_id':f's{i}','locale':'en_US','base_reviews':None,'display_packet':{'file':pp.name,'sha256':ph}if i==0 else None,'shop_mode':'geometry_only'if i<3 else 'none','shop_layout_hint':'auto','viewport':None,'panel_mode':'pips_only'if i<3 else 'none','palette_requested':i==0})
 config={'schema_version':SCHEMA,'source_scope':'generated_fixture_only','source_manifest':m,'frames':requests,'sequence':{'asset':asset,'index':idx,'ordered_source_ids':['s0','s1','s2']},'replay_manifest':replay};return config

def demo(base):
 base=Path(base);cfg=fixture(base);ref=save_ref(base,'analysis.json',cfg);out=base/'out';summary=run(base,ref,out);o=json.loads((out/'observations.json').read_text());rows=o['observations'];assert len(rows)==4 and summary['explicit_pts_rows']==3 and summary['unknown_time_rows']==1
 assert summary['actual_candidate_executions']=={'shop':2,'panel':1};assert summary['schedule_decisions']=={'run_inference':2,'skip_exact_repeat':1};assert rows[1]['timed_shop_schedule']['reason']=='exact_decoded_rgb_repeat';assert rows[1]['modules']['shop']['result'] is None;assert rows[2]['timed_shop_schedule']['reason']=='cut_or_continuity_unverified';assert rows[0]['modules']['panel']['result']['candidate_visible_pip_count']==2;assert rows[0]['modules']['palette']['status']=='withheld_reference_palette_on_generated_fixture_scope';assert rows[3]['source']['timing']is None
 assert rows[0]['replay_projection']['body_outcomes'][0]['reviewed_reference_lookup_candidate']=='DA_Sona19' and rows[0]['replay_projection']['body_outcomes'][0]['canonical_id']is None;assert all(x['canonical_id']is None for r in rows[:3]for x in r['replay_projection']['body_outcomes']);assert rows[3]['replay_projection']is None
 d=read_db(out/'atlas-stills.sqlite');assert d['scope']=='generated_fixture_only'and len(d['stills'])==4;assert not any(c['origin']=='machine_prediction'and c['status']=='known'for c in d['claims']);assert summary['known_machine_facts']==0;assert summary['trusted_canonical_assignments']==0;assert (out/'atlas-claims.jsonl').exists()
 result={'generated_source_rows':4,'generated_timed_rows':3,'untimed_still_rows':1,'actual_frozen_shop_geometry_executions':2,'actual_frozen_star_candidate_executions':1,'fixture_star_candidate_count':2,'exact_decoded_repeat_shop_skips':1,'cut_forced_shop_refreshes':1,'actual_reference_model_runs':0,'actual_gameplay_sources':0,'local_replay_projection_rows':3,'atlas_still_rows':len(d['stills']),'atlas_claim_rows':len(d['claims']),'atlas_sqlite_jsonl_roundtrip':'passed','known_machine_facts':0,'trusted_canonical_assignments':0,'skipped_shop_output_copied':False,'scope':'Generated original fixture only. Actual frozen geometric shop profile and pip candidate routines executed, no reference model or game detection claim. Reviewed fixture labels/PTS/replay geometry are deliberately generated assertions. Exact duplicate shop skip and verified local output shape only, no real accuracy or compute savings.'}
 print(json.dumps(result,indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--keep-dir',type=Path,help='new local directory to retain generated fixture and output')
 a=p.parse_args()
 if a.keep_dir is not None:
  base=a.keep_dir.resolve();base.mkdir(mode=0o700,parents=False,exist_ok=False);demo(base)
 else:
  with tempfile.TemporaryDirectory()as temp:demo(Path(temp))
if __name__=='__main__':main()
