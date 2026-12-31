"""Fixed MobileNet top4 prior to DINO; old dev source retention/timing."""
import json,time,collections
import numpy as np
from PIL import Image
from dense_feature_eval import Embedder,MobileEmbedder,ROOT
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
  r=panels[c['source_sha256']];sources.append((base/r['file'],c['source_sha256'],c['frame_size'],r['printed_name'],'en_US',r['body_bbox_xyxy_px'],r['body_crop_rgb_sha256'],c['candidates'],'contextual_post_disclosure'))
 r=json.loads(sp.read_text())['rows'][0];s=r['selected_detail_panel'];c=json.loads(sc.read_text());sources.append((base/r['source_dir']/r['source_file'],r['source_sha256'],c['frame_size'],s['printed_name'],'fr_FR',s['body_bbox_xyxy_px'],s['body_crop_rgb_sha256'],c['candidates'],'reviewed_direct_selection'))
 alias=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'];dp=ROOT/'private/dense-dino-linear-classifier.npz';mp=ROOT/'private/dense-mobilenet-linear-classifier.npz'
 assert sha(dp.read_bytes())=='6dd30a78920b6a7011c502eb3adb2febcb4932bb446f5ddb75842540899a26f5' and sha(mp.read_bytes())=='34ed1d575263e01217162901e3a36a77afca3f53149a8b668b3c3c85856b6a2f'
 prepared=[]
 for f,h,dims,name,loc,bb,hcrop,obs,tier in sources:
  assert sha(f.read_bytes())==h;im=Image.open(f).convert('RGB');assert list(im.size)==dims and sha(im.crop(bb).tobytes())==hcrop
  def key(o):return o.get('id',o.get('candidate_id'))
  strict=[o for o in obs if o['visual_role']=='plausible_unit_body'];order=sorted(((overlap(o['bbox_xyxy_px'],bb),key(o))for o in strict),reverse=True)
  target=order[0][1] if order and order[0][0]>=.3 and (len(order)==1 or order[0][0]-order[1][0]>=.15) else None
  for o in obs:assert sha(im.crop(o['bbox_xyxy_px']).tobytes())==o['crop_rgb_sha256']
  q=unique_query(alias,loc,name)
  for mode,subset in [('strict',strict),('broad',obs)]:prepared.append((im,subset,target,q,tier,mode))
 d=Embedder();m=MobileEmbedder();results=[]
 def rank(model,z,rgbs,ids,q):
  emb=[]
  for i in range(0,len(rgbs),4):
   v,_=model.batch(rgbs[i:i+4]);emb.extend(v)
  logits=np.asarray(emb)@z['coef'].T+z['intercept']
  return rank_local_bodies(logits,z['classes'].tolist(),ids,q)['ranked_body_hypotheses']
 with np.load(dp,allow_pickle=False)as dz,np.load(mp,allow_pickle=False)as mz:
  for im,obs,target,q,tier,mode in prepared:
   ids=[key(o)for o in obs];bb={key(o):o['bbox_xyxy_px']for o in obs}
   # Warm models already initialized; include crop preparation in each method.
   t=time.perf_counter_ns();full=rank(d,dz,[square_rgb(im.crop(bb[k]))for k in ids],ids,q);fullms=(time.perf_counter_ns()-t)/1e6
   t=time.perf_counter_ns();mobile=rank(m,mz,[square_rgb(im.crop(bb[k]))for k in ids],ids,q);kept=[r['observation_id']for r in mobile[:4]]
   rerank=rank(d,dz,[square_rgb(im.crop(bb[k]))for k in kept],kept,q);cascadems=(time.perf_counter_ns()-t)/1e6
   top3=[x['observation_id']for x in full[:3]];fullrank=next((i+1 for i,r in enumerate(full)if r['observation_id']==target),None);cascaderank=next((i+1 for i,r in enumerate(rerank)if r['observation_id']==target),None)
   results.append({'mode':mode,'tier':tier,'proposals':len(ids),'kept':len(kept),'target_retained':target in kept,'full_top3_kept':len(set(top3)&set(kept)),'full_top3_count':len(top3),'target_full_rank':fullrank,'target_cascade_rank':cascaderank,'full_ms':fullms,'cascade_ms':cascadems})
 out={'source_stills':3,'source_groups':2,'independent_new_scenes':0,'fixed_top_k':4,'results':{},'trusted_identity_assignments':0,'scope':'Old Janelle/Shaunz competitor sources only; fixed frozen generated-reference MobileNet query shortlist then original frozen DINO rerank, no real fit or tuning. Same source strict/broad sensitivity. Full and cascade warm CPU include crop preparation/backbones/classifier/ranking, exclude loading/initialization. n=3 per policy, no full-game speed/accuracy claim. Candidate ranking only. Keep full original prospective diagnostic.'}
 for mode in ('strict','broad'):
  v=[r for r in results if r['mode']==mode];out['results'][mode]={'frames':len(v),'body_proposals':sum(r['proposals']for r in v),'dino_cascade_crops':sum(r['kept']for r in v),'target_retained':sum(r['target_retained']for r in v),'full_dino_top3_retained':sum(r['full_top3_kept']for r in v),'full_dino_top3_opportunities':sum(r['full_top3_count']for r in v),'target_full_top1':sum(r['target_full_rank']==1 for r in v),'target_full_top3':sum(r['target_full_rank']is not None and r['target_full_rank']<=3 for r in v),'target_cascade_top1':sum(r['target_cascade_rank']==1 for r in v),'target_cascade_top3':sum(r['target_cascade_rank']is not None and r['target_cascade_rank']<=3 for r in v),'full_frame_p95_ms':pct([r['full_ms']for r in v],95),'cascade_frame_p95_ms':pct([r['cascade_ms']for r in v],95)}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-PANEL-BODY-LIGHTWEIGHT-DEV-AGGREGATE.json').open('x')as f:json.dump(out,f,indent=2)
if __name__=='__main__':main()
