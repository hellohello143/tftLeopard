"""Old development source equivalence, never new accuracy or threshold tuning."""
import json,time
import numpy as np
from PIL import Image
from dense_feature_eval import ROOT,feature,ranking_scores
from evaluate_dense_diagnostic import square_rgb
from panel_conditioned_body_rank import unique_query,rank_local_bodies
from shop_evidence_cascade import sha,pct
from palette_rank_portable import PaletteBank,square_rgb_portable

def main():
 base=ROOT.parent/'modern-global-acquisition/private'
 jp=base/'luna-twitch-janelle/PRIVATE-adjudicated-janelle-panel-bodies.json';jc=ROOT.parent/'entity-localization/fresh-board-review/private/janelle-native-competitor-review.json'
 sp=base/'luna-twitch-shaunz-panel/PRIVATE-consensus-shaunz-grids-snoodyboo-review.json';sc=ROOT.parent/'entity-localization/native1280-transfer/private/shaunz-native-competitor-review.json'
 assert sha(jp.read_bytes())=='546edfc4ad18e86f336053939c1f982bb32a3ba2e4018b44acd4d1216dd7ef3c' and sha(jc.read_bytes())=='a77611fbdd7418674e8dbe8bde48a8fa5dfec792fa21972be9f3807b71d8b658'
 assert sha(sp.read_bytes())=='f3c6abcf55cf32ac6264d339187f77d1eed92fc83fc0cdffb806a93007dd7a09' and sha(sc.read_bytes())=='aab37eab090a61912bac504fc7a191dd17bb22e1fdc12839280089d859a04c7e'
 panels={r['source_sha256']:r for r in json.loads(jp.read_text())['rows']};sources=[]
 for c in json.loads(jc.read_text())['rows']:
  r=panels[c['source_sha256']];sources.append((base/r['file'],c['source_sha256'],c['frame_size'],r['printed_name'],'en_US',c['candidates']))
 r=json.loads(sp.read_text())['rows'][0];s=r['selected_detail_panel'];c=json.loads(sc.read_text());sources.append((base/r['source_dir']/r['source_file'],r['source_sha256'],c['frame_size'],s['printed_name'],'fr_FR',c['candidates']))
 alias=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'];gpath=ROOT/'private/dense-feature-cache-dino/gallery.npz';expected='33ce8c8f6c239dcd9caa005c699405fda9549e947d6276c41e55b2fd71c05d18';assert sha(gpath.read_bytes())==expected
 with np.load(gpath,allow_pickle=False)as z:g={'labels':z['labels'],'palette':z['palette']}
 allowed=set(g['labels']);allowed.discard('');assert len(allowed)==94
 bank=PaletteBank(g['labels'],g['palette'],allowed);prepared=[];crop_total=0
 for p,h,dims,name,locale,obs in sources:
  assert sha(p.read_bytes())==h;im=Image.open(p).convert('RGB');assert list(im.size)==dims
  for o in obs:
   x=im.crop(o['bbox_xyxy_px']);assert sha(x.tobytes())==o['crop_rgb_sha256'];assert np.array_equal(square_rgb(x),square_rgb_portable(x));crop_total+=1
  z=[(o.get('id',o.get('candidate_id')),o['visual_role'],o['bbox_xyxy_px'])for o in obs];prepared.append((im,z,unique_query(alias,locale,name)))
 def old(im,z,q):
  out={}
  for mode,v in [('strict',[r for r in z if r[1]=='plausible_unit_body']),('broad',z)]:
   x={'palette':np.stack([feature(square_rgb(im.crop(a[2])),None)for a in v])};c,sc,_=ranking_scores(g,x,allowed,'palette');out[mode]=rank_local_bodies(sc,c.tolist(),[a[0]for a in v],q)
  return out
 def new(im,z,q):return bank.both(im,z,q)
 old_times=[];new_times=[];margins=[];row_count=0;per_scene=[]
 # Fixed 5 alternating timing replicates of each already used scene, not new samples.
 for im,z,q in prepared:
  a=old(im,z,q);b=new(im,z,q)
  for mode in ('strict','broad'):
   x=a[mode]['ranked_body_hypotheses'];y=b[mode]['ranked_body_hypotheses'];assert [(r['observation_id'],r['target_within_crop_rank'])for r in x]==[(r['observation_id'],r['target_within_crop_rank'])for r in y]
   assert a[mode]['strict_unique_shape_leader']==b[mode]['strict_unique_shape_leader']
   margins.extend(abs(r['target_vs_best_other_logit_margin']-s['target_vs_best_other_logit_margin']) for r,s in zip(x,y));row_count+=len(x)
  for i in range(5):
   order=[(old,old_times),(new,new_times)] if i%2==0 else [(new,new_times),(old,old_times)]
   for f,ts in order:
    t=time.perf_counter_ns();f(im,z,q);ts.append((time.perf_counter_ns()-t)/1e6)
 out={'source_stills':len(prepared),'source_groups_conservative':2,'native_crops_pixel_exact':crop_total,'old_vs_portable_rank_rows_exact':row_count,'max_abs_raw_margin_difference':max(margins),'reference_descriptor_count':len(g['labels']),'reference_classes':len(allowed),'timing_repeats_per_scene':5,'warm_original_two_modes_p50_ms':pct(old_times,50),'warm_original_two_modes_p95_ms':pct(old_times,95),'warm_portable_one_pass_p50_ms':pct(new_times,50),'warm_portable_one_pass_p95_ms':pct(new_times,95),'trusted_identity_assignments':0,'scope':'Previously used old Janelle/Shaunz development stills only. Pixel exact square preprocessing; exact full candidate rank order, within-crop class ranks and strict leaders identical to frozen two-pass implementation; raw float margin drift measured. Equivalence and combined strict+broad CPU timing, not new accuracy; repeated same sources timing only. No private source rows exported.'}
 print(json.dumps(out,indent=2));(ROOT/'PUBLIC-PALETTE-PORTABLE-EQUIVALENCE-AGGREGATE.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
