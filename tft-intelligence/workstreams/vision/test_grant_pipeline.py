#!/usr/bin/env python3
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from pipeline import run
from replay_demo import prepare_inputs
BASE=Path(__file__).resolve().parent
class GrantTest(unittest.TestCase):
 def test_lifecycle(self):
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp);D=prepare_inputs(t);db=t/'policy.sqlite';cmd=[sys.executable,str(BASE.parent/'acquisition'/'ingest.py'),'--db',str(db)]
        subprocess.run(cmd+['register','--media',str(D/'fixture.mkv'),'--grant',str(D/'grant.json'),'--evidence',str(D/'permission.txt')],check=True,capture_output=True)
        def go(path,inc):return run(D/'fixture.mkv',db,'vision-fixture-grant-1',D/'calibration.json',D/'mapping.json',t/path,.04,inc)
        with self.assertRaisesRegex(ValueError,'No active'):go('denied',False)
        rep=go('out',True)
        self.assertEqual(rep['decoded_samples'],7);self.assertEqual(rep['counts']['facts'],15);self.assertFalse(rep['training_or_public_release'])
        self.assertEqual(rep['first_fact_evidence']['evidence'][0]['sha256'],rep['asset_sha256'])
        self.assertEqual(sorted(p.name for p in (t/'out').iterdir()),['observations.jsonl','release.json','release.sqlite','verification.json'])
        subprocess.run(cmd+['revoke','vision-fixture-grant-1'],check=True,capture_output=True)
        with self.assertRaisesRegex(ValueError,'No active'):go('revoked',True)
        self.assertFalse((t/'revoked').exists())
if __name__=='__main__':unittest.main(verbosity=2)
