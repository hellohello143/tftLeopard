"""Grant-gated original pipeline smoke check, not an evaluation of learned models."""
from pathlib import Path
import tempfile,sys,subprocess
from PIL import Image
from common import *
from vision_candidate_adapter import experimental_candidate
HERE=Path(__file__).resolve().parent;project=HERE.parents[1]/'tft-intelligence/workstreams';p=project/'vision';f=p/'fixture'
sys.path.insert(0,str(p));from pipeline import run
with tempfile.TemporaryDirectory(dir=HERE) as td:
 t=Path(td);db=t/'rights.sqlite'
 cmd=[sys.executable,str(project/'acquisition/ingest.py'),'--db',str(db)]
 subprocess.run(cmd+['register','--media',str(f/'fixture.mkv'),'--grant',str(f/'grant.json'),'--evidence',str(f/'permission.txt')],check=True,capture_output=True)
 def go(out,allow):return run(f/'fixture.mkv',db,'vision-fixture-grant-1',f/'calibration.json',f/'mapping.json',t/out,.04,allow)
 def denied(out,allow):
  try:go(out,allow)
  except ValueError as e:
   if 'No active' not in str(e):raise
   return not (t/out).exists()
  raise RuntimeError('grant unexpectedly allowed')
 first=denied('should-deny',False)
 rep=go('passed',True);assert rep['decoded_samples']==7 and rep['counts']['facts']==15
 entries=0
 for row in (t/'passed/observations.jsonl').read_text().splitlines():
  data=json.loads(row)
  for o in data['observations']:
   # Synthetic fixture fields aren't in historical OCR taxonomy.
   # Insist adapter abstains before even touching nonexistent crop/model.
   candidate=experimental_candidate(None,o,lambda *_: (_ for _ in ()).throw(RuntimeError('model should not run')),{},source_sha256=data['asset_sha256'],pts=data['pts'],time_base=data['time_base'])
   assert candidate is None
   entries+=1
 subprocess.run(cmd+['revoke','vision-fixture-grant-1'],check=True,capture_output=True)
 last=denied('revoked',True)
 report=dict(scope='synthetic fixture only; original pipeline unchanged and adapter refuses unsupported fields',fixture_sha256=digest(f/'fixture.mkv'),pipeline_sha256=digest(p/'pipeline.py'),vision_sha256=digest(p/'vision.py'),source_pixels_exported=False,denies_without_fixture_allow=first,denies_revoked_grant=last,sampled_frames=rep['decoded_samples'],facts=rep['counts']['facts'],unsupported_obs_skipped_by_adapter=entries)
 dump(HERE/'integration-smoke.json',report)
 print(json.dumps(report,indent=2))
