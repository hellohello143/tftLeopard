"""Prospective independently reviewed panel/body visible item-square group rank."""
import argparse,json,time
from pathlib import Path
from PIL import Image
from item_group_correspondence_candidate import rank_groups
from shop_evidence_cascade import ROOT,sha,pct
def run(manifest,base):
 assert sha((ROOT/'item_group_correspondence_candidate.py').read_bytes())=='1b0722424fd022a906d0de9f8a62a3112cc538098d8c22c78496bd104d8800b2'
 assert sha((ROOT/'ITEM-GROUP-CORRESPONDENCE-FREEZE.json').read_bytes())=='6be3af30859f286f7164aeb2df729144f7cd7006c07998a882d071c624fa8492'
 seen=set();groups=set();rows=[];times=[]
 for s in json.loads(manifest.read_text())['rows']:
  p=(base/s['file']).resolve();assert base.resolve() in p.parents
  h=sha(p.read_bytes());assert h==s['source_sha256'] and h not in seen;seen.add(h);groups.add(s['group'])
  im=Image.open(p).convert('RGB');assert list(im.size)==s['native_size']
  competitors=s['competing_body_item_groups'];ids={g['body_observation_id'] for g in competitors}
  target=s.get('reviewed_selected_body_observation_id');tier=s['linkage_tier']
  assert tier in ('verified_direct_selection','contextual_selection','unknown_linkage')
  if tier!='unknown_linkage':assert target in ids
  else:assert target is None
  t=time.perf_counter_ns();o=rank_groups(im,h,s['reviewed_panel_item_group'],competitors,competitor_set_complete_reviewed=s['competitor_set_complete_reviewed']);times.append((time.perf_counter_ns()-t)/1e6)
  assert not o['association_verified'] and o['canonical_identity'] is None and o['item_identities'] is None
  rank=next((i+1 for i,r in enumerate(o['ranked_group_hypotheses']) if r['body_observation_id']==target),None)
  rows.append((tier,target,o['spatial_candidate_id'],rank,len(competitors),s['competitor_set_complete_reviewed']))
 out={'source_manifest_sha256':sha(manifest.read_bytes()),'source_stills':len(rows),'source_groups':len(groups),'supplied_body_groups':sum(r[4] for r in rows),'complete_competitor_sets':sum(r[5] is True for r in rows),'warm_frame_p95_ms':pct(times,95),'by_evidence_tier':{},'trusted_automatic_identity_assignments':0,'scope':'Selected panel/body visible square group appearance ranking on independently reviewed source-native item-square boxes/visibility; conditional on supplied groups, not automatic item detection. Direct and contextual linkage separate; unknown target not negative. No canonical item/unit identity, ownership or timeline. No tuning or exported row data.'}
 for k in ('verified_direct_selection','contextual_selection','unknown_linkage'):
  v=[r for r in rows if r[0]==k];known=k!='unknown_linkage'
  out['by_evidence_tier'][k]={'frames':len(v),'shape_target_top1':sum(r[3]==1 for r in v) if known else None,'shape_target_top3':sum(r[3] is not None and r[3]<=3 for r in v) if known else None,'shortlist_agreement':sum(r[2] is not None and r[2]==r[1] for r in v) if known else None,'shortlist_disagreement':sum(r[2] is not None and r[2]!=r[1] for r in v) if known else None,'withheld':sum(r[2] is None for r in v),'unscorable_shortlist':sum(r[2] is not None for r in v) if not known else 0}
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args();o=run(a.manifest,a.base);print(json.dumps(o,indent=2))
 with a.aggregate.open('x') as f:json.dump(o,f,indent=2)
