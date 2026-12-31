"""Training-free local body palette/shape nearest-reference on old dev."""
import json,time
import numpy as np
from PIL import Image
from dense_feature_eval import ROOT,feature,ranking_scores
from evaluate_dense_diagnostic import square_rgb
from evaluate_janelle_ring_context import overlap
from panel_conditioned_body_rank import unique_query,rank_local_bodies
from shop_evidence_cascade import sha,pct
def main():
 base=ROOT.parent/'modern-global-acquisition/private'
 jp=base/'luna-twitch-janelle/PRIVATE-adjudicated-janelle-panel-bodies.json';jc=ROOT.parent/'entity-localization/fresh-board-review/private/janelle-native-competitor-review.json'
 sp=base/'luna-twitch-shaunz-panel/PRIVATE-consensus-shaunz-grids-snoodyboo-review.json';sc=ROOT.parent/'entity-localization/native1280-transfer/private/shaunz-native-competitor-review.json'
 assert sha(jp.read_bytes())=='546edfc4ad18e86f336053939c1f982bb32a3ba2e4018b44acd4d1216dd7ef3c' and sha(jc.read_bytes())=='a77611fbdd7418674e8dbe8bde48a8fa5dfec792fa21972be9f3807b71d8b658'
 assert sha(sp.read_bytes())=='f3c6abcf55cf32ac6264d339187f77d1eed92fc83fc0cdffb806a93007dd7a09' and sha(sc.read_bytes())=='aab37eab090a61912bac504fc7a191dd17bb22e1fdc12839280089d859a04c7e'
 panels={r['source_sha256']:r for r in json.loads(jp.read_text())['rows']};sources=[]
 for c in json.loads(jc.read_text())['rows']:
  r=panels[c['source_sha256']];sources.append((base/r['file'],c['source_sha256'],c['frame_size'],r['printed_name'],'en_US',r['body_bbox_xyxy_px'],r['body_crop_rgb_sha256'],c['candidates']))
 r=json.loads(sp.read_text())['rows'][0];s=r['selected_detail_panel'];c=json.loads(sc.read_text());sources.append((base/r['source_dir']/r['source_file'],r['source_sha256'],c['frame_size'],s['printed_name'],'fr_FR',s['body_bbox_xyxy_px'],s['body_crop_rgb_sha256'],c['candidates']))
 alias=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'];gpath=ROOT/'private/dense-feature-cache-dino/gallery.npz'
 # Actual frozen bank SHA verified against its existing classifier manifest.
 expected=json.loads((ROOT/'private/dense-dino-classifier-manifest.json').read_text())['gallery_feature_cache_sha256'];assert sha(gpath.read_bytes())==expected
 with np.load(gpath,allow_pickle=False)as z:g={'labels':z['labels'],'palette':z['palette']}
 allowed=set(g['labels']);allowed.discard('');assert len(allowed)==94
 out=[]
 for p,h,dims,name,locale,bb,hcrop,obs in sources:
  assert sha(p.read_bytes())==h;im=Image.open(p).convert('RGB');assert list(im.size)==dims and sha(im.crop(bb).tobytes())==hcrop
  def key(o):return o.get('id',o.get('candidate_id'))
  strict=[o for o in obs if o['visual_role']=='plausible_unit_body'];order=sorted(((overlap(o['bbox_xyxy_px'],bb),key(o))for o in strict),reverse=True)
  target=order[0][1] if order and order[0][0]>=.30 and (len(order)==1 or order[0][0]-order[1][0]>=.15) else None
  for o in obs:assert sha(im.crop(o['bbox_xyxy_px']).tobytes())==o['crop_rgb_sha256']
  query=unique_query(alias,locale,name)
  for mode,v in [('strict',strict),('broad',obs)]:
   t=time.perf_counter_ns();q={'palette':np.stack([feature(square_rgb(im.crop(o['bbox_xyxy_px'])),None)for o in v])}
   classes,scores,_=ranking_scores(g,q,allowed,'palette');rr=rank_local_bodies(scores,classes.tolist(),[key(o)for o in v],query);ms=(time.perf_counter_ns()-t)/1e6
   rank=next((i+1 for i,j in enumerate(rr['ranked_body_hypotheses'])if j['observation_id']==target),None)
   globalrank=next((j['target_within_crop_rank']for j in rr['ranked_body_hypotheses']if j['observation_id']==target),None)
   out.append((mode,len(v),rank,globalrank,ms))
 result={'source_stills':3,'conservative_creator_groups':2,'gallery_reference_descriptors':len(g['labels']),'reference_classes':94,'gallery_sha256':expected,'results':{},'trusted_identity_assignments':0,'scope':'Old previously-used Janelle/Shaunz development-only nearest-reference foreground-weighted palette/occupancy descriptor, no DINO/MobileNet inference, no segmentation oracle or real training. Target-conditioned rank; same-source strict/broad sensitivity. Warm frame includes crop preparation, descriptors and nearest-neighbor ranks, excludes loading. No automatic association or fresh accuracy. No source rows/derived gallery shared.'}
 for mode in ('strict','broad'):
  v=[r for r in out if r[0]==mode];result['results'][mode]={'frames':len(v),'proposals':sum(r[1]for r in v),'target_local_top1':sum(r[2]==1 for r in v),'target_local_top3':sum(r[2]is not None and r[2]<=3 for r in v),'target_top4_retained':sum(r[2]is not None and r[2]<=4 for r in v),'target_global_top3':sum(r[3]is not None and r[3]<=3 for r in v),'frame_p95_ms':pct([r[4]for r in v],95)}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-PANEL-BODY-PALETTE-PROTOTYPE-DEV-AGGREGATE.json').open('x')as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
