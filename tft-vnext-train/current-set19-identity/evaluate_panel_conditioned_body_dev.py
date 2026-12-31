"""Target-conditioned retrieval diagnostic using only old Janelle/Shaunz competitors."""
import json,time,collections
import numpy as np
from PIL import Image
from dense_feature_eval import Embedder,ROOT
from evaluate_dense_diagnostic import square_rgb
from evaluate_janelle_ring_context import overlap
from panel_conditioned_body_rank import unique_query,rank_local_bodies,corroborate_group
from shop_evidence_cascade import sha,pct
def main():
 assert sha((ROOT/'panel_conditioned_body_rank.py').read_bytes())=='f14a15f5d916002c0d9cb4ae01015d2b714846da024aa65e12bdbb2af9a02102'
 assert sha((ROOT/'PANEL-CONDITIONED-BODY-FREEZE.json').read_bytes())=='ca8e4d029b11bbfb929cdef7e7153726b34c6c367fbf0c5d80ebe0ab2a8c9366'
 base=ROOT.parent/'modern-global-acquisition/private'
 jp=base/'luna-twitch-janelle/PRIVATE-adjudicated-janelle-panel-bodies.json';jc=ROOT.parent/'entity-localization/fresh-board-review/private/janelle-native-competitor-review.json'
 sp=base/'luna-twitch-shaunz-panel/PRIVATE-consensus-shaunz-grids-snoodyboo-review.json';sc=ROOT.parent/'entity-localization/native1280-transfer/private/shaunz-native-competitor-review.json'
 assert sha(jp.read_bytes())=='546edfc4ad18e86f336053939c1f982bb32a3ba2e4018b44acd4d1216dd7ef3c' and sha(jc.read_bytes())=='a77611fbdd7418674e8dbe8bde48a8fa5dfec792fa21972be9f3807b71d8b658'
 assert sha(sp.read_bytes())=='f3c6abcf55cf32ac6264d339187f77d1eed92fc83fc0cdffb806a93007dd7a09' and sha(sc.read_bytes())=='aab37eab090a61912bac504fc7a191dd17bb22e1fdc12839280089d859a04c7e'
 panels={r['source_sha256']:r for r in json.loads(jp.read_text())['rows']};sources=[]
 for c in json.loads(jc.read_text())['rows']:
  r=panels[c['source_sha256']];sources.append((base/r['file'],c['source_sha256'],c['frame_size'],r['printed_name'],'en_US',r['body_bbox_xyxy_px'],r['body_crop_rgb_sha256'],c['candidates'],'contextual_post_disclosure'))
 r=json.loads(sp.read_text())['rows'][0];s=r['selected_detail_panel'];c=json.loads(sc.read_text());sources.append((base/r['source_dir']/r['source_file'],r['source_sha256'],c['frame_size'],s['printed_name'],'fr_FR',s['body_bbox_xyxy_px'],s['body_crop_rgb_sha256'],c['candidates'],'reviewed_direct_selection'))
 alias=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'];cp=ROOT/'private/dense-dino-linear-classifier.npz';assert sha(cp.read_bytes())=='6dd30a78920b6a7011c502eb3adb2febcb4932bb446f5ddb75842540899a26f5'
 # Freeze target overlap mapping before scoring any body logits.
 prepared=[]
 for f,h,dims,name,loc,bb,hcrop,obs,tier in sources:
  assert sha(f.read_bytes())==h;im=Image.open(f).convert('RGB');assert list(im.size)==dims and sha(im.crop(bb).tobytes())==hcrop
  def key(o):return o.get('id',o.get('candidate_id'))
  strict=[o for o in obs if o['visual_role']=='plausible_unit_body'];ordered=sorted(((overlap(o['bbox_xyxy_px'],bb),key(o))for o in strict),reverse=True)
  target=ordered[0][1] if ordered and ordered[0][0]>=.3 and (len(ordered)==1 or ordered[0][0]-ordered[1][0]>=.15) else None
  for o in obs:assert sha(im.crop(o['bbox_xyxy_px']).tobytes())==o['crop_rgb_sha256']
  prepared.append((im,obs,target,unique_query(alias,loc,name),tier,name))
 emb=Embedder();results=[];times=[]
 with np.load(cp,allow_pickle=False) as m:
  classes=m['classes'].tolist()
  for im,obs,target,q,tier,name in prepared:
   t=time.perf_counter_ns();vectors=[]
   for i in range(0,len(obs),4):
    v,_=emb.batch([square_rgb(im.crop(o['bbox_xyxy_px']))for o in obs[i:i+4]]);vectors.extend(v)
   logits=np.asarray(vectors)@m['coef'].T+m['intercept'];times.append((time.perf_counter_ns()-t)/1e6)
   for mode,indices in [('strict',[i for i,o in enumerate(obs)if o['visual_role']=='plausible_unit_body']),('broad',list(range(len(obs))))]:
    ids=[key(obs[i])for i in indices];o=rank_local_bodies(logits[indices],classes,ids,q)
    rank=next((i+1 for i,r in enumerate(o['ranked_body_hypotheses'])if r['observation_id']==target),None)
    target_row=next((r for r in o['ranked_body_hypotheses']if r['observation_id']==target),None)
    hidden=corroborate_group(o,{},body_competitor_set_complete_reviewed=False,item_competitor_set_complete_reviewed=False);assert hidden['candidate_body_observation_id'] is None
    results.append({'name':name,'tier':tier,'mode':mode,'candidates':len(indices),'target_overlap_mapped':target is not None,'local_target_rank':rank,'target_within_crop_rank':target_row['target_within_crop_rank'] if target_row else None,'strict_unique_shape_leader':o['strict_unique_shape_leader'] is not None,'strict_leader_agrees':o['strict_unique_shape_leader']==target if o['strict_unique_shape_leader'] is not None and target else False})
 result={'source_stills':len(prepared),'source_groups':2,'unique_queries':sum(q is not None for _,_,_,q,_,_ in prepared),'independent_new_scenes':0,'results_by_mode_tier':{},'warm_all_competitor_frame_p95_ms':pct(times,95),'trusted_identity_assignments':0,'multicue_spatial_shortlists':0,'scope':'Old already-used Janelle and Shaunz competitor crops only; target-conditioned new method developmental diagnostic, no independent source increase. Literal unique panel reference alias is query, not body proof. Two contextual post-disclosure and one direct reviewed outline; unique prior box overlap before scoring. Strict/broad same source, competitor sets incomplete, no item-group evidence, therefore no spatial association or canonical assignment. Original frozen DINO, no tuning. No source rows exported.'}
 for mode in ('strict','broad'):
  for tier in ('contextual_post_disclosure','reviewed_direct_selection'):
   v=[r for r in results if r['mode']==mode and r['tier']==tier];result['results_by_mode_tier'][mode+'_'+tier]={'frames':len(v),'body_proposals':sum(r['candidates']for r in v),'target_local_top1':sum(r['local_target_rank']==1 for r in v),'target_local_top3':sum(r['local_target_rank']is not None and r['local_target_rank']<=3 for r in v),'target_global_top1':sum(r['target_within_crop_rank']==1 for r in v),'target_global_top3':sum(r['target_within_crop_rank']is not None and r['target_within_crop_rank']<=3 for r in v),'strict_unique_shape_leaders':sum(r['strict_unique_shape_leader']for r in v),'strict_unique_shape_leader_agreements':sum(r['strict_leader_agrees']for r in v)}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-PANEL-CONDITIONED-BODY-DEV-AGGREGATE.json').open('x')as f:json.dump(result,f,indent=2)
 with (ROOT/'private/panel-conditioned-body-dev-ranks.json').open('x')as f:json.dump(results,f,indent=2)
if __name__=='__main__':main()
