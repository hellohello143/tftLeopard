"""Integration smoke for earlier reviewed literal English and French tooltips."""
import json,collections
from pathlib import Path
from reviewed_tooltip_evidence import ROOT,sha,export_tooltip_review
def review(h):return {'source_sha256':h,'verified':True,'reviewers':['reviewer-a','reviewer-b']}
def base_record(h):return {'source_sha256':h,'native_size':[1280,720],'capture_patch':None,'timestamp':None,'owner':None,'clicked_outcome':None,'world_body_holder':None,'canonical_item_id':None}
def main():
 a=ROOT.parent/'modern-global-acquisition/private';pho=a/'luna-twitch-phoenixaa-items/PRIVATE-consensus-phoenixaa-review.json';fr=a/'luna-twitch-bysands-item/PRIVATE-consensus-item-review.json'
 assert sha(pho.read_bytes())=='9b5d1ddc0828b07d31a134295ad8018c466b6cddc8dbb4cd8637548c3250969f'
 assert sha(fr.read_bytes())=='89101c9df683a7b8f0bc94f54cea54240bce89e3a1e2104fd8d739935c7bf14d'
 prepared=[]
 for j,s in enumerate(json.loads(pho.read_text())['rows'][:2]):
  h=s['source_sha256'];t=s['item_tooltip'];r=review(h);record=base_record(h)
  record['tooltip']=r|{'printed_title':t['title'],'outer_bbox':t['outer_xyxy'],'icon_bbox':t['icon_xyxy'],'title_bbox':t['title_xyxy']}
  record['stats']=[r|{'printed_stat_text':t['visible_stat_text'],'bbox':t['outer_xyxy']}]
  record['description_summary']=r|{'reviewed_visible_summary':t['description_fact'],'bbox':t['outer_xyxy']}
  # First row has no established footer, so unknown instead of ownership assertion.
  if j==1:record['footer']=r|{'role':'printed_equipped_item_owner_footer','printed_text':t['owner_footer_printed'],'text_bbox':t['owner_name_xyxy'],'portrait_bbox':t['owner_portrait_xyxy']}
  if j==0:
   record['armory']=r|{'outer_bbox':s['armory_outer_xyxy'],'offers':[r|{'printed_title':q['printed_name'],'outer_bbox':q['outer_xyxy'],'title_bbox':q['title_xyxy'],'icon_bbox':q['icon_xyxy']}for q in s['offers']]}
  prepared.append((a/s['source_dir']/s['source_file'],h,record,'phoenixaa'))
 s=json.loads(fr.read_text());h=s['source_sha256'];t=s['tooltip'];r=review(h);record=base_record(h)
 record['tooltip']=r|{'printed_title':t['title_printed'],'outer_bbox':t['outer_xyxy'],'title_bbox':t['title_xyxy'],'icon_bbox':t['icon_xyxy']}
 record['stats']=[r|{'printed_stat_text':t['visible_stat_text'],'bbox':t['luna_upper_stat_xyxy']},r|{'printed_stat_text':t['visible_description_fragment'],'bbox':t['luna_second_stat_xyxy']}]
 # French lower footer obscured; preserve unknown and no owner association.
 prepared.append((fr.parent/s['source_file'],h,record,'bysands'))
 obs=collections.Counter();edges=collections.Counter();counts=collections.Counter();private=[]
 for i,(path,h,r,g) in enumerate(prepared):
  atlas,graph=export_tooltip_review(path,h,r,locator='authorized-local-reviewed-tooltip-'+str(i),group_key=g)
  counts['source_stills']+=1;counts['atlas_claims']+=len(atlas['claims']);counts['literal_known_claims']+=sum(c['status']=='known' for c in atlas['claims']);counts['known_item_unit_holder_claims']+=sum(c['status']=='known' and c['field'] in ('item.identity','unit.identity','item.holder_relation')for c in atlas['claims'])
  counts['unknown_footer_sources']+=int('footer_literal_or_semantics' in graph['unknowns'])
  obs.update(x['kind']for x in graph['visual_observations']);edges.update(x['role']for x in graph['display_associations']);private.append({'atlas':atlas,'graph':graph})
 with (ROOT/'private/reviewed-tooltip-evidence-smoke.json').open('x') as f:json.dump(private,f,indent=2)
 result={'source_creator_groups':2,'counts':dict(counts),'visual_observation_counts':dict(obs),'display_association_role_counts':dict(edges),'trusted_automatic_identity_assignments':0,'scope':'Previously reviewed two English Phoenixaa and one French bysands 1280 native-source tooltip contexts, all exact source hashes. Literal tooltip titles, stat fragments and offered titles are manual reviewed UI text only. Phoenixaa combat printed equipped-item owner footer recorded as UI label, not world-body/holder relation; armory and obscured French footers unknown. Two English description summaries nonliteral. No clicked/chosen/equipped outcome, item identity or consumable target inference; no new model scoring. Full Atlas and graph stay private.'}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-REVIEWED-TOOLTIP-EVIDENCE-SMOKE-AGGREGATE.json').open('x') as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
