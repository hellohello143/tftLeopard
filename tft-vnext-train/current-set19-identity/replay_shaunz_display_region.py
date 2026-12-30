"""Reviewed Shaunz near-bench display selection, no deployment/owner/time."""
import json,math
from PIL import Image
from selected_panel_evidence import export_selected_panel,ROOT,sha
from selected_panel_screen_region import export_screen_region
def main():
 base=ROOT.parent/'modern-global-acquisition/private';p=base/'luna-twitch-shaunz-panel/PRIVATE-consensus-shaunz-grids-snoodyboo-review.json'
 assert sha(p.read_bytes())=='f3c6abcf55cf32ac6264d339187f77d1eed92fc83fc0cdffb806a93007dd7a09'
 row=json.loads(p.read_text())['rows'][0];s=row['selected_detail_panel'];h=row['source_sha256'];path=base/row['source_dir']/row['source_file']
 assert sha(path.read_bytes())==h;im=Image.open(path).convert('RGB');assert im.size==(1280,720) and sha(im.crop(s['body_bbox_xyxy_px']).tobytes())==s['body_crop_rgb_sha256']
 r={'source_sha256':h,'verified':True,'reviewers':['reviewer-a','reviewer-b']}
 item_boxes=s['luna_visible_empty_item_slots_xyxy'];panel_group=[min(x[0]for x in item_boxes),min(x[1]for x in item_boxes),max(x[2]for x in item_boxes),max(x[3]for x in item_boxes)]
 # Cyan outline visible around body; evidence uses broad reviewed body box,
 # not a fictitious exact ring ROI. Panel three empty visible item positions
 # are manually reviewed visual zero icon count, not actual equipment state.
 record={'source_sha256':h,'native_size':[1280,720],'capture_patch':None,'timestamp':None,'owner':None,
  'panel':r|{'printed_name':s['printed_name'],'outer_bbox':s['panel_outer_xyxy']},
  'body':r|{'bbox':s['body_bbox_xyxy_px'],'bbox_roi_sha256':s['body_crop_rgb_sha256']},
  'selection':r|{'direct_visible_selection':True,'competing_target_unresolved':False,'evidence_kind':'unambiguous_visible_selection','selection_bbox':s['body_bbox_xyxy_px']},
  'stars':r|{'visible_pip_count':s['visible_header_pip_count'],'bbox':s['pip_xyxy']},
  'panel_items':r|{'visible_square_count':s['visible_carried_item_icons'],'bbox':panel_group}}
 atlas,graph=export_selected_panel(path,h,record,locator='authorized-local-shaunz-reviewed-source',group_key='shaunz')
 # Use root reviewed contact, uncertainty at least observed inter-reviewer
 # disagreement plus 2 pixels (coarse display margin, not calibrated).
 u=math.ceil(math.dist(s['contact_point_xy_px'],s['luna_contact_point_xy_px']))+2
 context={'source_sha256':h,'native_size':[1280,720],'capture_patch':None,'timestamp':None,'owner':None,'canonical_identity':None,'deployment_cell':None,'bench_slot':None,
  'region':r|{'display_region_kind':'near_bench_display_strip','bbox':s['near_bench_rectangle_xyxy']},
  'contact':r|{'contact_observed':True,'point_xy_px':s['contact_point_xy_px'],'uncertainty_px':u}}
 # Coaching observer context is documented source context, not asserted
 # verified own/spectator view geometry; keep typed view role unknown.
 display=export_screen_region(path,atlas,graph,context)
 with (ROOT/'private/shaunz-selected-display-evidence.json').open('x')as o:json.dump({'atlas':atlas,'selected_visual_graph':graph,'screen_region_companion':display},o,indent=2)
 out={'source_stills':1,'native_size':[1280,720],'atlas_literal_known_and_reviewed_geometry_claims':sum(q['status']=='known'for q in atlas['claims']),'known_canonical_unit_or_item_holder_claims':sum(q['status']=='known'and q['field']in('unit.identity','item.identity','item.holder_relation')for q in atlas['claims']),'reviewed_source_selection_edges':sum(x['kind']=='selected_detail_panel_for_body'for x in graph['reviewed_associations']),'reviewed_icon_group_edges':sum(x['kind']=='corresponding_visible_icon_groups'for x in graph['reviewed_associations']),'reviewed_visible_panel_star_pips':s['visible_header_pip_count'],'visible_panel_item_icons_reviewed_count':s['visible_carried_item_icons'],'visible_panel_item_slot_squares_reviewed_count':s['visible_item_slot_squares'],'body_item_group_status':'unknown','reviewed_contact_disagreement_px':round(math.dist(s['contact_point_xy_px'],s['luna_contact_point_xy_px']),3),'conservative_contact_radius_px':u,'display_region_status':display['display_region_association_status'],'display_region_kind':display['display_region_kind'],'view_role':display['view_role'],'trusted_automatic_identity_assignments':0,'scope':'One source-local manual two-reviewer selected bench display body; literal Gragas panel text, one visible header pip, three visible empty panel slots/zero carried panel icon pixels. No inferred unit tier/equipment, body item group remains unknown. Near-bench rectangle and root contact reviewed; independent contact disagreement explicitly expanded with conservative (not calibrated) radius, entirely inside display strip. No deployment/slot or player ownership. Source coaching/observer context noted; typed view role unknown (no camera/owner verification). Exact capture patch/PTS unverified. No automatic selection/identity or source rows published.'}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-SHAUNZ-SELECTED-DISPLAY-EVIDENCE-AGGREGATE.json').open('x')as o:json.dump(out,o,indent=2)
if __name__=='__main__':main()
