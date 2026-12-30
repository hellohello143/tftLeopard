"""Frozen ring cue on independently supplied Shaunz competitors, strict and broad."""
import json,time
from PIL import Image
from selection_ring_candidate import associate_candidates
from shop_evidence_cascade import ROOT,sha
from evaluate_janelle_ring_context import overlap
def main():
 assert sha((ROOT/'selection_ring_candidate.py').read_bytes())=='25e1e4f4bce287270ab65e8081afecdc1f58d3fcede90e48ba9bd339fefb65f5'
 base=ROOT.parent/'modern-global-acquisition/private';p=base/'luna-twitch-shaunz-panel/PRIVATE-consensus-shaunz-grids-snoodyboo-review.json';comp=ROOT.parent/'entity-localization/native1280-transfer/private/shaunz-native-competitor-review.json'
 assert sha(p.read_bytes())=='f3c6abcf55cf32ac6264d339187f77d1eed92fc83fc0cdffb806a93007dd7a09' and sha(comp.read_bytes())=='aab37eab090a61912bac504fc7a191dd17bb22e1fdc12839280089d859a04c7e'
 s=json.loads(p.read_text())['rows'][0];c=json.loads(comp.read_text());h=s['source_sha256'];f=base/s['source_dir']/s['source_file'];assert sha(f.read_bytes())==h==c['source_sha256'];im=Image.open(f).convert('RGB');assert list(im.size)==c['frame_size']
 targetbbox=s['selected_detail_panel']['body_bbox_xyxy_px'];assert sha(im.crop(targetbbox).tobytes())==s['selected_detail_panel']['body_crop_rgb_sha256']
 for b in c['candidates']:assert sha(im.crop(b['bbox_xyxy_px']).tobytes())==b['crop_rgb_sha256']
 strict=[b for b in c['candidates']if b['visual_role']=='plausible_unit_body'];ordered=sorted([(overlap(b['bbox_xyxy_px'],targetbbox),b['candidate_id'])for b in strict],reverse=True)
 target=ordered[0][1] if ordered and ordered[0][0]>=.3 and (len(ordered)==1 or ordered[0][0]-ordered[1][0]>=.15) else None
 out={}
 for kind,set_ in [('strict_plausible',strict),('broad_with_contaminants',c['candidates'])]:
  obs=[{'observation_id':b['candidate_id'],'source_sha256':h,'bbox_xyxy_px':b['bbox_xyxy_px'],'point_xy_px':b['point_xy_px']}for b in set_]
  t=time.perf_counter_ns();o=associate_candidates(im,h,list(im.size),obs,{'source_sha256':h,'visible_unit_panel_reviewed':True,'panel_evidence_id':'consensus_source_panel'})
  ms=(time.perf_counter_ns()-t)/1e6;assert o['canonical_id'] is None and not o['association_verified']
  got=o['spatial_candidate_id'];rank=next((i+1 for i,v in enumerate(o['ranked_ring_candidates'])if v['observation_id']==target),None)
  out[kind]={'competitor_count':len(obs),'observed_contacts':sum(b['foot_contact_observed']for b in set_),'target_overlap_mapped':target is not None,'target_shape_rank':rank,'spatial_shortlist_count':int(got is not None),'target_agreement':int(got is not None and target is not None and got==target),'target_disagreement':int(got is not None and target is not None and got!=target),'unknown_spatial_output':got is None,'warm_frame_competitor_ms':ms}
 result={'source_stills':1,'native_size':[1280,720],'strict_and_broad_same_source':True,'panel_review_manifest_sha256':sha(p.read_bytes()),'competitor_review_manifest_sha256':sha(comp.read_bytes()),'results':out,'trusted_identity_assignments':0,'scope':'Independent reviewer-proposed whole field/bench competitors with partial visibility and mostly uncertain contact estimates, strict plausible actors and broad distractors separately. Direct reviewed cyan outline-selected display body mapped to competitor by pre-inference unique IoU overlap; no competitor coords changed. Frozen original ring-shape cue; shape may not represent cyan outline. No automatic selected association, owner, deployment or canonical identity. Same one source, no independent increase for sensitivity run. No tuning or per-row output.'}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-SHAUNZ-RING-CONTEXT-AGGREGATE.json').open('x')as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
