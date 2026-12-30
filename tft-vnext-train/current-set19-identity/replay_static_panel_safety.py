"""Actual static-review adapter safety diagnostic, not video tracking performance."""
from pathlib import Path
import json, hashlib,sys,time
from PIL import Image
from panel_body_track import from_geometry,PanelBodyTracker,rational_time
from candidate_evidence import Catalog
R=Path(__file__).resolve().parent
A=R.parent/'modern-global-acquisition/private'
G=R.parent/'board-coordinate-map/private'
def main():
 cat=Catalog();tracker=PanelBodyTracker(cat.lookup_name);count=0;unknown=0;time_unknown=0;reviewed_geometry=0
 for name in ('penguin_own_gameplay_derivative','riot_staged_letterboxed'):
  source=json.loads((G/(name+'.json')).read_text())['profile']
  mapping=json.loads((G/(name+'-predictions.json')).read_text())['mapping']
  path=A/source['source_name']; sha=hashlib.sha256(path.read_bytes()).hexdigest();dims=list(Image.open(path).size)
  assert sha==source['source_sha256']==mapping['source_sha256'] and dims==source['frame_size']==mapping['frame_size']
  # Exact replay of previously reviewed *static* map. No timestamps, no
  # verified exact 19.2, no selected-name evidence; do not reinterpret it.
  f={'source_sha256':sha,'frame_size':dims,'view':source['view'],'phase':source['phase'],'context_verified':False}
  bodies=from_geometry(f,mapping,{})
  count+=len(bodies);reviewed_geometry+=sum(b['geometry_verified'] for b in bodies)
  time_unknown+=int(rational_time(f) is None)
  got=tracker.step(f,bodies)
  unknown+=sum(r['canonical_id'] is None and r['candidate_identity'] is None for r in got)
 assert count==unknown and time_unknown==2
 # Key result: no "known" identity, irrespective of reviewed geometry alone.
 o={'source_groups':2,'real_static_frames':2,'geometry_position_observations':count,'reviewed_owner_deployment_positions':reviewed_geometry,'unknown_identity_positions':unknown,'static_frames_without_time':time_unknown,'verified_time_addressable_real_pairs':0,'real_trajectory_accuracy':None,'scope':'Actual retained prior development geometry adapter smoke only. Patches/timestamps not verified, no named selection association. No independent holdout touched; no identities or track hypotheses emitted. Separately 13 generated unit tests verify reset/ambiguity contract.'}
 print(json.dumps(o,indent=2))
 with (R/'PUBLIC-PANEL-BODY-TRACK-SAFETY-AGGREGATE.json').open('x') as out:json.dump(o,out,indent=2)
if __name__=='__main__':main()
