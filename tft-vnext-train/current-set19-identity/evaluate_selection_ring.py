"""Source-held real ring association diagnostic, never an admitted label."""
import argparse,json,time
from pathlib import Path
from PIL import Image
from selection_ring_candidate import associate_candidates
from shop_evidence_cascade import ROOT,sha,pct
def run(manifest,base):
 assert sha((ROOT/'selection_ring_candidate.py').read_bytes())=='25e1e4f4bce287270ab65e8081afecdc1f58d3fcede90e48ba9bd339fefb65f5'
 assert sha((ROOT/'SELECTION-RING-FREEZE.json').read_bytes())=='7418098bd293fe9467dde4d89d27dedcfc5f36c82a3d243cd86d4d56da60c351'
 seen=set();groups=set();stats={'frames':0,'body_contact_candidates':0,'verified_direct_link_frames':0,'unknown_link_frames':0,'explicit_no_link_frames':0,'correct_spatial_shortlists':0,'wrong_spatial_shortlists':0,'withheld_direct':0,'unverified_link_shortlists':0,'explicit_no_link_false_shortlists':0,'trusted_identity_assignments':0};times=[]
 for s in json.loads(manifest.read_text())['rows']:
  path=(base/s['file']).resolve();assert base.resolve() in path.parents
  h=sha(path.read_bytes());assert h==s['source_sha256'] and h not in seen;seen.add(h);groups.add(s['group'])
  im=Image.open(path).convert('RGB');assert list(im.size)==s['native_size']
  obs=s['body_contact_observations'];ids={o['observation_id'] for o in obs}
  assert len(ids)==len(obs) and all(o['source_sha256']==h for o in obs)
  target=s.get('verified_selected_observation_id');kind=s['linkage_status']
  assert kind in ('verified_direct_selection','unknown_linkage','verified_no_link')
  assert (target in ids) if kind=='verified_direct_selection' else (target is None)
  # Panel existence independently reviewed; no name evidence enters ring code.
  t=time.perf_counter_ns();r=associate_candidates(im,h,list(im.size),obs,s.get('panel_evidence'))
  times.append((time.perf_counter_ns()-t)/1e6);assert not r['association_verified'] and r['canonical_id'] is None
  candidate=r['spatial_candidate_id'];stats['frames']+=1;stats['body_contact_candidates']+=len(obs)
  if kind=='verified_direct_selection':
   stats['verified_direct_link_frames']+=1
   if candidate==target:stats['correct_spatial_shortlists']+=1
   elif candidate is None:stats['withheld_direct']+=1
   else:stats['wrong_spatial_shortlists']+=1
  elif kind=='unknown_linkage':
   stats['unknown_link_frames']+=1;stats['unverified_link_shortlists']+=int(candidate is not None)
  else:
   stats['explicit_no_link_frames']+=1;stats['explicit_no_link_false_shortlists']+=int(candidate is not None)
 return {'source_manifest_sha256':sha(manifest.read_bytes()),'source_groups':len(groups),'counts':stats,'warm_frame_candidate_shape_p95_ms':pct(times,95),'scope':'Real still ring-shape diagnostic on supplied body-contact hypotheses, not automatic full-frame detection. Verified selected target requires independent direct source link; unknown linkage is not a negative label. Source-bound panel existence only; no canonical IDs or verified association, no ownership or patch claim. No thresholds changed. Per-row source/observations stay private.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args();r=run(a.manifest,a.base);print(json.dumps(r,indent=2))
 with a.aggregate.open('x') as f:json.dump(r,f,indent=2)
