"""Prospective source-local target-conditioned DINO competitor retrieval."""
import argparse,json,time
from pathlib import Path
from PIL import Image
import numpy as np
from dense_feature_eval import Embedder,ROOT
from evaluate_dense_diagnostic import square_rgb
from panel_conditioned_body_rank import unique_query,rank_local_bodies,corroborate_group
from item_group_correspondence_candidate import rank_groups
from evaluate_janelle_ring_context import overlap
from shop_evidence_cascade import sha,pct
def run(manifest,base,excluded):
 assert sha((ROOT/'panel_conditioned_body_rank.py').read_bytes())=='f14a15f5d916002c0d9cb4ae01015d2b714846da024aa65e12bdbb2af9a02102'
 assert sha((ROOT/'PANEL-CONDITIONED-BODY-FREEZE.json').read_bytes())=='ca8e4d029b11bbfb929cdef7e7153726b34c6c367fbf0c5d80ebe0ab2a8c9366'
 assert sha((ROOT/'item_group_correspondence_candidate.py').read_bytes())=='1b0722424fd022a906d0de9f8a62a3112cc538098d8c22c78496bd104d8800b2'
 cp=ROOT/'private/dense-dino-linear-classifier.npz';assert sha(cp.read_bytes())=='6dd30a78920b6a7011c502eb3adb2febcb4932bb446f5ddb75842540899a26f5'
 aliases=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'];seen=set(excluded);prepared=[];groups=set()
 # Validate and bind independent body geometry and selected-target overlap
 # before any model inference. No shifting to panel review coordinates.
 for s in json.loads(manifest.read_text())['rows']:
  f=(base/s['file']).resolve();assert base.resolve() in f.parents;h=sha(f.read_bytes());assert h==s['source_sha256'] and h not in seen;seen.add(h);groups.add(s['group'])
  im=Image.open(f).convert('RGB');assert list(im.size)==s['native_size']
  obs=s['body_competitors'];ids={o['observation_id']for o in obs};assert len(ids)==len(obs)
  for o in obs:
   assert o['source_sha256']==h and sha(im.crop(o['bbox_xyxy_px']).tobytes())==o['crop_rgb_sha256']
  tier=s['linkage_tier'];assert tier in ('verified_direct_selection','contextual_selection','unknown_linkage')
  target=None
  if tier!='unknown_linkage':
   bb=s['reviewed_target_bbox'];assert sha(im.crop(bb).tobytes())==s['target_crop_rgb_sha256']
   strict=[o for o in obs if o['visual_role']=='plausible_unit_body'];ordered=sorted(((overlap(o['bbox_xyxy_px'],bb),o['observation_id'])for o in strict),reverse=True)
   if ordered and ordered[0][0]>=.30 and (len(ordered)==1 or ordered[0][0]-ordered[1][0]>=.15):target=ordered[0][1]
  q=unique_query(aliases,s['locale'],s.get('reviewed_printed_panel_name'))
  prepared.append((s,im,obs,target,q,tier))
 rows=[];times=[];m=Embedder()
 with np.load(cp,allow_pickle=False)as z:
  classes=z['classes'].tolist()
  for s,im,obs,target,q,tier in prepared:
   t=time.perf_counter_ns();item=s.get('reviewed_panel_item_group');item_groups=s.get('competing_body_item_groups',[])
   if item:
    assert all(g['body_observation_id']in {o['observation_id']for o in obs} for g in item_groups)
    it=rank_groups(im,s['source_sha256'],item,item_groups,competitor_set_complete_reviewed=s.get('item_competitor_set_complete_reviewed',False))
   else:it={}
   if obs and q is not None:
    v=[]
    for i in range(0,len(obs),4):
     emb,_=m.batch([square_rgb(im.crop(o['bbox_xyxy_px']))for o in obs[i:i+4]]);v.extend(emb)
    logits=np.asarray(v)@z['coef'].T+z['intercept']
    for mode,idx in [('strict',[i for i,o in enumerate(obs)if o['visual_role']=='plausible_unit_body']),('broad',list(range(len(obs))))]:
     ids=[obs[i]['observation_id']for i in idx];result=rank_local_bodies(logits[idx],classes,ids,q);target_row=next((r for r in result['ranked_body_hypotheses']if r['observation_id']==target),None)
     rank=next((i+1 for i,r in enumerate(result['ranked_body_hypotheses'])if r['observation_id']==target),None)
     fused=corroborate_group(result,it,body_competitor_set_complete_reviewed=s.get('body_competitor_set_complete_reviewed',False),item_competitor_set_complete_reviewed=s.get('item_competitor_set_complete_reviewed',False))
     assert not fused['association_verified'] and fused['canonical_identity'] is None
     rows.append({'mode':mode,'tier':tier,'target_mapped':target is not None,'target_local_rank':rank,'target_global_rank':target_row['target_within_crop_rank']if target_row else None,'unique_shape_leader':result['strict_unique_shape_leader'],'shape_agrees':target is not None and result['strict_unique_shape_leader']==target,'fused':fused['candidate_body_observation_id'],'fused_agrees':target is not None and fused['candidate_body_observation_id']==target,'body_proposals':len(ids)})
   times.append((time.perf_counter_ns()-t)/1e6)
 out={'source_manifest_sha256':sha(manifest.read_bytes()),'source_stills':len(prepared),'source_groups':len(groups),'unique_reference_queries':sum(q is not None for _,_,_,_,q,_ in prepared),'warm_frame_all_proposals_p95_ms':pct(times,95),'results_by_mode_tier':{},'trusted_identity_assignments':0,'scope':'Fresh source-local retrieval from separately reviewed panel literal query and independently frozen body proposals. Exact class reference may not be capture patch. Target overlap before inference, no box shifts. Strict vs broad same source sensitivity, verified direct vs contextual vs unknown separate. Item cue requires reviewed complete groups, no identity assignment; any fused result is review-only. No private body/score rows exported, no tuning.'}
 for mode in ('strict','broad'):
  for tier in ('verified_direct_selection','contextual_selection','unknown_linkage'):
   v=[r for r in rows if r['mode']==mode and r['tier']==tier];out['results_by_mode_tier'][mode+'_'+tier]={'frames':len(v),'body_proposals':sum(r['body_proposals']for r in v),'target_overlap_mapped':sum(r['target_mapped']for r in v),'target_local_top1':sum(r['target_local_rank']==1 for r in v),'target_local_top3':sum(r['target_local_rank'] is not None and r['target_local_rank']<=3 for r in v),'target_global_top1':sum(r['target_global_rank']==1 for r in v),'target_global_top3':sum(r['target_global_rank']is not None and r['target_global_rank']<=3 for r in v),'unique_shape_leaders':sum(r['unique_shape_leader']is not None for r in v),'unique_shape_leader_agreements':sum(r['shape_agrees']for r in v),'multicue_shortlists':sum(r['fused']is not None for r in v),'multicue_agreements':sum(r['fused_agrees']for r in v)}
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--exclude-source-sha',action='append',required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args();o=run(a.manifest,a.base,a.exclude_source_sha);print(json.dumps(o,indent=2))
 with a.aggregate.open('x')as f:json.dump(o,f,indent=2)
