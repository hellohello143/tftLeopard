"""Same-source native panel portrait and prior ring context resolution comparison."""
from pathlib import Path
import json,time
import numpy as np
from PIL import Image
from icon_retrieval import ReferenceMatcher,features
from selection_ring_candidate import associate_candidates
from shop_evidence_cascade import ROOT,sha,pct
def main():
 a=ROOT.parent/'modern-global-acquisition/private';f=a/'luna-twitch-named-upgrades';p=ROOT/'private/named-panel-ring-resolution-frozen.json'
 assert sha((ROOT/'selection_ring_candidate.py').read_bytes())=='25e1e4f4bce287270ab65e8081afecdc1f58d3fcede90e48ba9bd339fefb65f5'
 data=json.loads(p.read_text());catalog=json.loads((ROOT/'catalog.json').read_text());m=ReferenceMatcher(catalog,ROOT/'private');th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
 ranks=[];ring=[];times=[]
 for s in data['rows']:
  expected=[r['canonical_id'] for r in catalog['rows'] if r['display_name_en_US']==s['printed_name']];assert len(expected)==1
  rr={}
  for k,base in [('low',a),('high',f)]:
   q=base/s[k+'_file'];assert sha(q.read_bytes())==s[k+'_sha'];im=Image.open(q).convert('RGB')
   crop=im.crop(s[k+'_panel']);assert sha(crop.tobytes())==s[k+'_panel_hash']
   score=(m.matrix@features(crop)).reshape(len(m.ids),6).max(1);idx=np.argsort(-score,kind='stable');rank=[m.ids[i] for i in idx].index(expected[0])+1
   p0=m.predict(crop,th);rr[k]={'rank':rank,'correct_frozen_gate':p0['canonical_id']==expected[0],'would_admit':p0['canonical_id'] is not None}
   if k=='high' and 'high_competitors' in s:
    obs=s['high_competitors'];assert all(sha(im.crop(b['bbox_xyxy_px']).tobytes())==b['crop_hash'] for b in obs)
    t=time.perf_counter_ns();o=associate_candidates(im,s['high_sha'],list(im.size),obs,{'source_sha256':s['high_sha'],'visible_unit_panel_reviewed':True,'panel_evidence_id':'frozen_linked_resolution_manifest'})
    times.append((time.perf_counter_ns()-t)/1e6);assert o['canonical_id'] is None and not o['association_verified']
    target=s.get('contextual_target_overlap_id');got=o['spatial_candidate_id'];rnk=next((i+1 for i,v in enumerate(o['ranked_ring_candidates']) if v['observation_id']==target),None)
    ring.append({'target_mapped':target is not None,'shortlist':got is not None,'context_agreement':got is not None and target is not None and got==target,'context_disagreement':got is not None and target is not None and got!=target,'target_shape_rank':rnk,'competitor_count':len(obs)})
  ranks.append(rr)
 summary={}
 for k in ('low','high'):
  summary[k]={'top1':sum(r[k]['rank']==1 for r in ranks),'top3':sum(r[k]['rank']<=3 for r in ranks),'top10':sum(r[k]['rank']<=10 for r in ranks),'correct_frozen_gate':sum(r[k]['correct_frozen_gate'] for r in ranks),'gate_would_admit':sum(r[k]['would_admit'] for r in ranks)}
 result={'panel_pairs':len(ranks),'independent_new_scenes':0,'panel_rank_metrics':summary,'panel_rank_improved':sum(r['high']['rank']<r['low']['rank'] for r in ranks),'panel_rank_same':sum(r['high']['rank']==r['low']['rank'] for r in ranks),'panel_rank_worsened':sum(r['high']['rank']>r['low']['rank'] for r in ranks),'ring_high_resolution_frames':len(ring),'ring_high_competitors':sum(r['competitor_count'] for r in ring),'ring_high_shortlists':sum(r['shortlist'] for r in ring),'ring_high_context_agreements':sum(r['context_agreement'] for r in ring),'ring_high_context_disagreements':sum(r['context_disagreement'] for r in ring),'ring_high_unknown_frames':sum(not r['shortlist'] for r in ring),'ring_high_context_target_top1_shape':sum(r['target_shape_rank']==1 for r in ring),'ring_high_context_target_top3_shape':sum(r['target_shape_rank'] is not None and r['target_shape_rank']<=3 for r in ring),'ring_high_warm_full_competitor_p95_ms':pct(times,95),'ring_low_previously_scored_context_agreements':0,'ring_low_previously_scored_context_disagreements':2,'trusted_identity_assignments':0,'scope':'Same three repeated 640/1280 native source preview pairs. Detail panel full art strip incl trait overlays pre-frozen exact doubled profile, directly printed names used only as label; not body ID or ownership. High resolution ring on same independent competitor geometry scaled ×2, two contextual post-disclosure target overlaps, no new source independence or patch/PTS. Original ring algorithm unchanged; low comparison from prior stored diagnostic; no new threshold fit or promotion.'}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-PANEL-RING-RESOLUTION-AGGREGATE.json').open('x') as o:json.dump(result,o,indent=2)
 with (ROOT/'private/panel-ring-resolution-ranks.json').open('x') as o:json.dump({'panel':ranks,'ring':ring},o,indent=2)
if __name__=='__main__':main()
