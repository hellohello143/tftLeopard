"""Reviewed Portuguese consumable tooltip target/count source-local smoke."""
import json,collections
from pathlib import Path
from reviewed_tooltip_evidence import ROOT,sha,export_tooltip_review,validate_tooltip_graph
from selected_panel_evidence import validate_graph
def main():
 base=ROOT.parent/'modern-global-acquisition/private';p=base/'luna-twitch-tftoddy-item/PRIVATE-consensus-tftoddy-dalesom-review.json'
 assert sha(p.read_bytes())=='2bc327d0b479cf59a6e017a0066a362edd8e460527f2552b96702336ec459d76'
 s=json.loads(p.read_text())['rows'][0];t=s['tooltip'];h=s['source_sha256'];path=base/s['source_dir']/s['source_file'];assert sha(path.read_bytes())==h
 r={'source_sha256':h,'verified':True,'reviewers':['reviewer-a','reviewer-b']}
 record={'source_sha256':h,'native_size':[1280,720],'capture_patch':None,'timestamp':None,'owner':None,'clicked_outcome':None,'world_body_holder':None,'canonical_item_id':None,
  'tooltip':r|{'printed_title':t['title'],'outer_bbox':t['outer_xyxy'],'title_bbox':t['title_xyxy'],'icon_bbox':t['icon_xyxy']},
  'remaining_uses':r|{'visible_uses_count':t['remaining_uses'],'consumable_context_reviewed':True,'bbox':t['uses_text_xyxy']},
  'description_summary':r|{'reviewed_visible_summary':t['visible_description_fact'],'bbox':t['description_xyxy']},
  'footer':r|{'role':'printed_consumable_target_footer','printed_text':t['footer_printed_target'],'text_bbox':t['footer_text_xyxy'],'portrait_bbox':t['footer_portrait_xyxy']}}
 atlas,graph=export_tooltip_review(path,h,record,locator='authorized-local-consumable-tooltip',group_key='tftoddy')
 assert len(graph['display_associations'])==1 and graph['display_associations'][0]['role']=='printed_consumable_target_footer'
 assert not any(c['status']=='known' and c['field'] in ('item.identity','unit.identity','item.holder_relation')for c in atlas['claims'])
 with (ROOT/'private/reviewed-portuguese-consumable-evidence.json').open('x') as o:json.dump({'atlas':atlas,'graph':graph},o,indent=2)
 # Revalidate previous private graph exports under the hardened validators
 # without reading new images or running recognition again.
 prior=json.loads((ROOT/'private/reviewed-tooltip-evidence-smoke.json').read_text())
 assert all(validate_tooltip_graph(x['graph'],x['atlas']) for x in prior)
 assert validate_graph(json.loads((ROOT/'private/phoenixaa-selected-visual-graph.json').read_text()),json.loads((ROOT/'private/phoenixaa-selected-atlas.json').read_text()))
 d={'source_stills':1,'native_source_size':[1280,720],'locale':'pt_BR','literal_known_claims':sum(c['status']=='known' for c in atlas['claims']),'known_item_unit_holder_claims':0,'visual_observation_counts':dict(collections.Counter(x['kind']for x in graph['visual_observations'])),'consumable_target_display_edges':1,'equipped_owner_display_edges':0,'displayed_consumable_uses_count':t['remaining_uses'],'prior_private_graphs_revalidated':4,'trusted_automatic_identity_assignments':0,'scope':'Two-reviewer Portuguese consumable source: literal tooltip title, reviewed visible remaining-use count six, nonliteral reviewed description summary and printed target footer token. Target UI relation is explicitly not equipped item owner, world body, item application or clicked outcome. Exact source hash; no new model scoring or canonical item identity. Earlier private graph validations only; no source rows/media exported.'}
 print(json.dumps(d,indent=2))
 with (ROOT/'PUBLIC-REVIEWED-CONSUMABLE-EVIDENCE-SMOKE-AGGREGATE.json').open('x') as o:json.dump(d,o,indent=2)
if __name__=='__main__':main()
