#!/usr/bin/env python3
"""From 7 VFR source frames to a normalized release with proven, queryable evidence pointers."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from normalize import build,filehash
from replay_demo import run_demo
BASE=Path(__file__).resolve().parent; SCHEMA=BASE.parent/'schema'/'tftdb.py'
def cmd(*a):return json.loads(subprocess.check_output([sys.executable,str(SCHEMA),*map(str,a)]))
class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        tmp = tempfile.TemporaryDirectory()
        c.addClassCleanup(tmp.cleanup)
        c.root = Path(tmp.name)
        c.summary = run_demo(c.root)
        c.obs_path = c.root / 'results/observations.jsonl'
        c.map_path = c.root / 'fixture/mapping.json'
        c.rows = [json.loads(line) for line in c.obs_path.read_text().splitlines()]
        c.m = json.loads(c.map_path.read_text())

    def test_timeline_and_evidence_chains(self):
        self.assertEqual(self.summary['dataset_class'], 'synthetic')
        self.assertEqual(self.summary['samples'], 7)
        self.assertEqual(self.summary['observations'], 15)
        self.assertEqual(self.summary['evidence_chains'], 5)
        timeline = self.summary['timeline']
        self.assertEqual(timeline[2]['candidates'], {})
        self.assertEqual(timeline[4]['withheld']['fixture.counter_text'], 'declared_occlusion')
        self.assertEqual(timeline[5]['candidates']['fixture.counter_text'], '57')
        self.assertEqual(len((self.root / 'results/tracklets.jsonl').read_text().splitlines()), 5)

    def test_release_to_agent_query(self):
        d=build(self.rows,self.m,filehash(self.map_path),filehash(self.obs_path))
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t); p=folder/'release.json';p.write_text(json.dumps(d));db=folder/'release.db'
            self.assertEqual(cmd('validate',p)['counts']['facts'],15)
            self.assertEqual(cmd('verify-sources',p,'--root',self.root)['sources'][0]['status'],'match')
            self.assertEqual(cmd('build',p,db)['counts']['evidence'],15)
            report=cmd('verify',db);self.assertTrue(report)
            fid=next(f['id'] for f in d['facts'] if f['field'].endswith('counter_text') and f['value']=='42')
            evidence=cmd('evidence',db,'fact',fid)['evidence'];self.assertEqual(len(evidence),1)
            pointer=json.loads(evidence[0]['pointer']);self.assertEqual(pointer['pts'],0)
            self.assertEqual(pointer['roi_rgb_sha256'],self.rows[0]['observations'][0]['roi_rgb_sha256'])
            self.assertEqual(evidence[0]['bbox'],[.1,.185,.3,.345])
            self.assertTrue(all(f['access']=='retrospective' and f['available_ms'] is None for f in d['facts']))
    def test_legacy_and_mixed_version_evidence(self):
        rows = [dict(r, schema_version="tft-vision/0.2.0") for r in self.rows]
        def normalize(records):
            return build(records, self.m, "1"*64, "2"*64)
        self.assertEqual(normalize(rows)["runs"][0]["version"], "tft-vision/0.2.0")
        rows[-1]["schema_version"] = "tft-vision/0.3.0"
        with self.assertRaisesRegex(ValueError, "Mixed extractor"):
            normalize(rows)
        with self.assertRaisesRegex(ValueError, "Empty observation"):
            normalize([])

    def test_missing_mapping_or_rights_fails(self):
        for mutation in ({'rights':'unknown'},{'rights_reviewed':False},{'canonical_game_key':''},{'calibration_sha256':'0'*64},{'dataset_class':'real'},{'spans':[]}):
            m={**self.m,**mutation}
            with self.assertRaises(ValueError):build(self.rows,m,'1'*64,'2'*64)
    def test_excluded_training_and_no_phantom_positives(self):
        d=build(self.rows,self.m,'1'*64,'2'*64)
        self.assertFalse(d['events']);self.assertFalse(d['rounds'])
        self.assertEqual(sum(f['status']=='known' for f in d['facts']),9)
        self.assertEqual(sum(f['status']=='not_visible' for f in d['facts']),1)
        self.assertEqual(sum(f['status']=='unknown' for f in d['facts']),5)
        self.assertEqual(d['split_groups'][0]['partition'],'unsplit')
if __name__=='__main__':unittest.main(verbosity=2)
