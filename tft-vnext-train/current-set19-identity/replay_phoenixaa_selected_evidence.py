"""Source-local manual consensus replay plus rank-only two-icon appearance check."""
import json,time
from pathlib import Path
from PIL import Image
import numpy as np
from selected_panel_evidence import export_selected_panel,ROOT,sha
from icon_retrieval import features
def halves(im,box):
 l,t,r,b=box;mid=(l+r)//2
 # Fixed source rectangle partition. Existing appearance feature comparison;
 # small 8% interior trim removes bordering slot frame. No name or art labels.
 out=[]
 for x,y,z,q in [(l,t,mid,b),(mid,t,r,b)]:
  dx=max(0,round((z-x)*.08));dy=max(0,round((q-y)*.08));out.append(im.crop((x+dx,y+dy,z-dx,q-dy)))
 return out
def main():
 a=ROOT.parent/'modern-global-acquisition/private';p=a/'luna-twitch-phoenixaa-items/PRIVATE-consensus-phoenixaa-review.json'
 assert sha(p.read_bytes())=='9b5d1ddc0828b07d31a134295ad8018c466b6cddc8dbb4cd8637548c3250969f'
 row=json.loads(p.read_text())['rows'][2];s=row['selected_panel'];h=row['source_sha256'];source=a/row['source_dir']/row['source_file']
 assert sha(source.read_bytes())==h;im=Image.open(source).convert('RGB');assert im.size==(1280,720)
 assert sha(im.crop(s['body_bbox_xyxy_px']).tobytes())==s['body_crop_rgb_sha256']
 review={'source_sha256':h,'verified':True,'reviewers':['reviewer-a','reviewer-b']}
 r={'source_sha256':h,'native_size':[1280,720],'capture_patch':None,'timestamp':None,'owner':None,
    'panel':review|{'printed_name':s['printed_name'],'outer_bbox':s['panel_outer_xyxy']},
    'body':review|{'bbox':s['body_bbox_xyxy_px'],'bbox_roi_sha256':s['body_crop_rgb_sha256']},
    'selection':review|{'direct_visible_selection':True,'competing_target_unresolved':False,'evidence_kind':'unambiguous_visible_selection','selection_bbox':s['visible_ring_bbox_xyxy']},
    'stars':review|{'visible_pip_count':s['printed_star_pips'],'bbox':s['star_pips_xyxy']},
    'panel_items':review|{'visible_square_count':s['panel_item_icon_count'],'bbox':s['panel_item_squares_xyxy']},
    'body_items':review|{'visible_square_count':2,'bbox':s['body_item_squares_xyxy']},
    'icon_group_correspondence':review|{'matching_visible_square_appearances':True,'individual_pairs_verified':False}}
 atlas,graph=export_selected_panel(source,h,r,locator='authorized-local-still',group_key='phoenixaa-source-family')
 assert len(graph['reviewed_associations'])==2 and len(graph['visual_observations'])==4
 with (ROOT/'private/phoenixaa-selected-atlas.json').open('x') as o:json.dump(atlas,o,indent=2)
 with (ROOT/'private/phoenixaa-selected-visual-graph.json').open('x') as o:json.dump(graph,o,indent=2)
 # Diagnostic: within same reviewed source, score both possible appearance
 # correspondences. No actual alternative holder, no threshold, no item ID.
 x=halves(im,s['panel_item_squares_xyxy']);y=halves(im,s['body_item_squares_xyxy'])
 t=time.perf_counter_ns();v=np.stack([features(q)for q in x]);u=np.stack([features(q)for q in y]);sim=v@u.T
 direct=float((sim[0,0]+sim[1,1])/2);swapped=float((sim[0,1]+sim[1,0])/2)
 out={'source_stills':1,'native_size':[1280,720],'atlas_claims':len(atlas['claims']),'atlas_literal_and_geometry_known_claims':sum(c['status']=='known' for c in atlas['claims']),'atlas_known_unit_item_or_holder_claims':sum(c['status']=='known' and c['field'] in ('unit.identity','item.identity','item.holder_relation')for c in atlas['claims']),'visual_observations':len(graph['visual_observations']),'reviewed_source_local_selection_edges':sum(x['kind']=='selected_detail_panel_for_body'for x in graph['reviewed_associations']),'reviewed_appearance_group_edges':sum(x['kind']=='corresponding_visible_icon_groups'for x in graph['reviewed_associations']),'visible_panel_star_pips':s['printed_star_pips'],'visible_panel_icon_squares':s['panel_item_icon_count'],'visible_selected_body_icon_squares':2,'icon_fixed_partition_mean_direct_cosine':direct,'icon_fixed_partition_mean_swapped_cosine':swapped,'icon_correspondence_margin':direct-swapped,'icon_comparison_ms':(time.perf_counter_ns()-t)/1e6,'trusted_automatic_identity_assignments':0,'scope':'One actual source-local manually reviewed direct selection. Atlas literal observed name and reviewed bbox are known manual observations; canonical unit and item identities/holder ownership remain unknown. Companion graph contains two reviewed edges, not machine-inferred. Star pips are literal visual count, not inferred unit tier. Icon group correspondence is reviewed appearance only; fixed split cosine compares correlated same-source group partitions, not independent distractor validation, not individual item identity or calibrated confidence. No capture patch/PTS/owner. Per-source Atlas and graph remain private.'}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-PHOENIXAA-SELECTED-EVIDENCE-AGGREGATE.json').open('x') as o:json.dump(out,o,indent=2)
if __name__=='__main__':main()
