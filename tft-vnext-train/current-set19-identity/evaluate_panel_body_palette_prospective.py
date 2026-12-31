"""Prospective frozen reference palette rank on source-local competitor sets."""
import argparse,json,time
from pathlib import Path
from PIL import Image
import numpy as np
from dense_feature_eval import ROOT,feature,ranking_scores
from evaluate_dense_diagnostic import square_rgb
from evaluate_janelle_ring_context import overlap
from panel_conditioned_body_rank import unique_query,rank_local_bodies
from shop_evidence_cascade import sha,pct
def run(manifest,base,excluded):
 alias=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'];gpath=ROOT/'private/dense-feature-cache-dino/gallery.npz'
 expected='33ce8c8f6c239dcd9caa005c699405fda9549e947d6276c41e55b2fd71c05d18';assert sha(gpath.read_bytes())==expected
 with np.load(gpath,allow_pickle=False)as z:g={'labels':z['labels'],'palette':z['palette']}
 allowed=set(g['labels']);allowed.discard('');assert len(allowed)==94
 seen=set(excluded);groups=set();prepared=[]
 # Freeze mapping of context/direct target to independent candidates before ranking.
 for s in json.loads(manifest.read_text())['rows']:
  path=(base/s['file']).resolve();assert base.resolve()in path.parents;h=sha(path.read_bytes());assert h==s['source_sha256'] and h not in seen;seen.add(h);groups.add(s['group'])
  im=Image.open(path).convert('RGB');assert list(im.size)==s['native_size']
  obs=s['body_competitors'];ids={o['observation_id']for o in obs};assert len(ids)==len(obs)
  for o in obs:assert o['source_sha256']==h and sha(im.crop(o['bbox_xyxy_px']).tobytes())==o['crop_rgb_sha256']
  tier=s['linkage_tier'];assert tier in ('verified_direct_selection','contextual_selection','unknown_linkage')
  target=None
  if tier!='unknown_linkage':
   bb=s['reviewed_target_bbox'];assert sha(im.crop(bb).tobytes())==s['target_crop_rgb_sha256']
   strict=[o for o in obs if o['visual_role']=='plausible_unit_body'];ordered=sorted(((overlap(o['bbox_xyxy_px'],bb),o['observation_id'])for o in strict),reverse=True)
   if ordered and ordered[0][0]>=.30 and (len(ordered)==1 or ordered[0][0]-ordered[1][0]>=.15):target=ordered[0][1]
  q=unique_query(alias,s['locale'],s.get('reviewed_printed_panel_name'));prepared.append((s,im,obs,target,q,tier))
 rows=[]
 for s,im,obs,target,q,tier in prepared:
  for mode,v in [('strict',[o for o in obs if o['visual_role']=='plausible_unit_body']),('broad',obs)]:
   m=None;global_rank=None;t=time.perf_counter_ns()
   if v and q is not None:
    x={'palette':np.stack([feature(square_rgb(im.crop(o['bbox_xyxy_px'])),None)for o in v])}
    ids,scores,_=ranking_scores(g,x,allowed,'palette')
    rank=rank_local_bodies(scores,ids.tolist(),[o['observation_id']for o in v],q)
    z=rank['ranked_body_hypotheses'];m=next((i+1 for i,r in enumerate(z)if r['observation_id']==target),None)
    global_rank=next((r['target_within_crop_rank']for r in z if r['observation_id']==target),None)
   rows.append({'mode':mode,'tier':tier,'proposals':len(v),'target_mapped':target is not None,'query_resolved':q is not None,'local_rank':m,'global_rank':global_rank,'ms':(time.perf_counter_ns()-t)/1e6})
 out={'source_manifest_sha256':sha(manifest.read_bytes()),'source_stills':len(prepared),'creator_groups':len(groups),'gallery_sha256':expected,'reference_descriptors':len(g['labels']),'reference_classes':len(allowed),'unique_queries':sum(q is not None for _,_,_,_,q,_ in prepared),'by_mode_tier':{},'trusted_identity_assignments':0,'scope':'Prospective distinct source native crops, independently reviewed competitors and reviewed panel literal query; direct/contextual/unknown link separate. Original reference-only foreground-weighted palette/occupancy nearest templates; no learned inference or real fit. Strict/broad same sources, no complete/exhaustive guarantee, no spatial or canonical promotion. Warm CPU includes native crop/feature/NN/rank, excludes load/init. No source rows exported; unknown linkage not negative identity.'}
 for mode in ('strict','broad'):
  for tier in ('verified_direct_selection','contextual_selection','unknown_linkage'):
   v=[r for r in rows if r['mode']==mode and r['tier']==tier];known=tier!='unknown_linkage';out['by_mode_tier'][mode+'_'+tier]={'frames':len(v),'proposals':sum(r['proposals']for r in v),'target_overlap_mapped':sum(r['target_mapped']for r in v),'query_resolved':sum(r['query_resolved']for r in v),'target_local_top1':sum(r['local_rank']==1 for r in v)if known else None,'target_local_top3':sum(r['local_rank']is not None and r['local_rank']<=3 for r in v)if known else None,'target_local_top4':sum(r['local_rank']is not None and r['local_rank']<=4 for r in v)if known else None,'target_global_top3':sum(r['global_rank']is not None and r['global_rank']<=3 for r in v)if known else None,'warm_frame_p95_ms':pct([r['ms']for r in v],95)}
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--exclude-source-sha',action='append',required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args();o=run(a.manifest,a.base,a.exclude_source_sha);print(json.dumps(o,indent=2))
 with a.aggregate.open('x')as f:json.dump(o,f,indent=2)
