"""Frozen real ring candidate diagnostic on independent competitor sets."""
import json,time
from pathlib import Path
from PIL import Image
from selection_ring_candidate import associate_candidates
from shop_evidence_cascade import ROOT,sha,pct
def overlap(a,b):
 l,t=max(a[0],b[0]),max(a[1],b[1]);r,bot=min(a[2],b[2]),min(a[3],b[3])
 i=max(0,r-l)*max(0,bot-t)
 u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i
 return i/u if u else 0.
def main():
 assert sha((ROOT/'selection_ring_candidate.py').read_bytes())=='25e1e4f4bce287270ab65e8081afecdc1f58d3fcede90e48ba9bd339fefb65f5'
 assert sha((ROOT/'SELECTION-RING-FREEZE.json').read_bytes())=='7418098bd293fe9467dde4d89d27dedcfc5f36c82a3d243cd86d4d56da60c351'
 base=ROOT.parent/'modern-global-acquisition/private'
 panel=base/'luna-twitch-janelle/PRIVATE-adjudicated-janelle-panel-bodies.json'
 comp=ROOT.parent/'entity-localization/fresh-board-review/private/janelle-native-competitor-review.json'
 assert sha(panel.read_bytes())=='546edfc4ad18e86f336053939c1f982bb32a3ba2e4018b44acd4d1216dd7ef3c'
 assert sha(comp.read_bytes())=='a77611fbdd7418674e8dbe8bde48a8fa5dfec792fa21972be9f3807b71d8b658'
 panels={r['source_sha256']:r for r in json.loads(panel.read_text())['rows']};prepared=[]
 # All competitor links are fixed independently before model invocation.
 for s in json.loads(comp.read_text())['rows']:
  h=s['source_sha256'];r=panels[h];p=base/r['file'];assert sha(p.read_bytes())==h
  im=Image.open(p).convert('RGB');assert list(im.size)==s['frame_size']==r['source_dimensions']
  assert sha(im.crop(r['body_bbox_xyxy_px']).tobytes())==r['body_crop_rgb_sha256']
  rows=[]
  for b in s['candidates']:
   assert sha(im.crop(b['bbox_xyxy_px']).tobytes())==b['crop_rgb_sha256']
   rows.append({'observation_id':b['id'],'source_sha256':h,'bbox_xyxy_px':b['bbox_xyxy_px'],'point_xy_px':b['point_xy_px']})
  ordered=sorted(((overlap(b['bbox_xyxy_px'],r['body_bbox_xyxy_px']),b['id'])for b in s['candidates'] if b['visual_role']=='plausible_unit_body'),reverse=True)
  # Mapping is research diagnostic only: require clear unique spatial overlap
  # of the independent competitor box and contextual panel body crop. Do not
  # move/replace its box/contact with panel reviewer selected target coordinates.
  target=ordered[0][1] if ordered and ordered[0][0]>=.30 and (len(ordered)==1 or ordered[0][0]-ordered[1][0]>=.15) else None
  prepared.append((im,h,rows,target,len([b for b in s['candidates'] if b['foot_contact_observed']]),len([b for b in s['candidates'] if b['visual_role']!='plausible_unit_body']),r['printed_name']))
 results=[];times=[]
 for im,h,obs,target,contacts,unclear,printed in prepared:
  t=time.perf_counter_ns();o=associate_candidates(im,h,list(im.size),obs,{'source_sha256':h,'visible_unit_panel_reviewed':True,'panel_evidence_id':'independently_reviewed_panel_manifest_'+sha(panel.read_bytes())})
  times.append((time.perf_counter_ns()-t)/1e6);assert o['canonical_id'] is None and not o['association_verified']
  candidates=o['ranked_ring_candidates'];rank=next((i+1 for i,x in enumerate(candidates) if x['observation_id']==target),None)
  got=o['spatial_candidate_id']
  results.append({'reviewed_panel_name':printed,'competitors':len(obs),'uncertain_or_avatar_competitors':unclear,'explicit_observed_contacts':contacts,'mapped_contextual_overlap_target':target is not None,'target_shape_rank':rank,'any_candidate':got is not None,'contextual_target_agreement':got is not None and target is not None and got==target,'contextual_target_disagreement':got is not None and target is not None and got!=target,'unknown_spatial_output':got is None})
 out={'source_stills':len(results),'conservative_source_groups':1,'native_size':[640,360],'all_competitors':sum(r['competitors'] for r in results),'uncertain_or_avatar_competitors':sum(r['uncertain_or_avatar_competitors'] for r in results),'explicit_observed_contacts':sum(r['explicit_observed_contacts'] for r in results),'unambiguous_overlap_context_targets':sum(r['mapped_contextual_overlap_target'] for r in results),'spatial_shortlists':sum(r['any_candidate'] for r in results),'contextual_target_agreements':sum(r['contextual_target_agreement'] for r in results),'contextual_target_disagreements':sum(r['contextual_target_disagreement'] for r in results),'unknown_output_frames':sum(r['unknown_spatial_output'] for r in results),'targets_top1_shape_rank':sum(r['target_shape_rank']==1 for r in results),'targets_top3_shape_rank':sum(r['target_shape_rank'] is not None and r['target_shape_rank']<=3 for r in results),'warm_frame_all_competitors_p95_ms':pct(times,95),'panel_manifest_sha256':sha(panel.read_bytes()),'competitor_manifest_sha256':sha(comp.read_bytes()),'trusted_identity_assignments':0,'scope':'Separate reviewer supplied all plausible native boxes/contact estimates plus ambiguous/avatar distractors without knowing panel-selected targets. Position review partial/nonexhaustive, most contacts estimated; panel-body linkage corroborated post-disclosure, not blind verified direct selection truth. Unique IoU overlap maps contextual expected target prior to inference; actual cue rank is conditional on given proposals. No patch, ownership, selection association, timing or canonical identity established. No per-source rows exported.'}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-JANELLE-RING-CONTEXT-AGGREGATE.json').open('x') as f:json.dump(out,f,indent=2)
 with (ROOT/'private/janelle-ring-context-diagnostic.json').open('x') as f:json.dump(results,f,indent=2)
if __name__=='__main__':main()
