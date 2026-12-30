#!/usr/bin/env python3
"""From 7 VFR source frames to a normalized release with proven, queryable evidence pointers."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from normalize import build,filehash
from vision import decode
BASE=Path(__file__).resolve().parent; SCHEMA=BASE.parent/'schema'/'tftdb.py'
def cmd(*a):return json.loads(subprocess.check_output([sys.executable,str(SCHEMA),*map(str,a)]))
class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.rows=[json.loads(l) for l in (BASE/'checks/fixture-observations.jsonl').read_text().splitlines()]
        c.m=json.loads((BASE/'fixture/mapping.json').read_text())
    def test_release_to_agent_query(self):
        d=build(self.rows,self.m,filehash(BASE/'fixture/mapping.json'),filehash(BASE/'checks/fixture-observations.jsonl'))
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t); p=folder/'release.json';p.write_text(json.dumps(d));db=folder/'release.db'
            self.assertEqual(cmd('validate',p)['counts']['facts'],15)
            self.assertEqual(cmd('verify-sources',p,'--root',BASE)['sources'][0]['status'],'match')
            self.assertEqual(cmd('build',p,db)['counts']['evidence'],15)
            report=cmd('verify',db);self.assertTrue(report)
            fid=next(f['id'] for f in d['facts'] if f['field'].endswith('counter_text') and f['value']=='42')
            evidence=cmd('evidence',db,'fact',fid)['evidence'];self.assertEqual(len(evidence),1)
            pointer=json.loads(evidence[0]['pointer']);self.assertEqual(pointer['pts'],0)
            self.assertEqual(pointer['roi_rgb_sha256'],self.rows[0]['observations'][0]['roi_rgb_sha256'])
            self.assertEqual(evidence[0]['bbox'],[.1,.185,.3,.345])
            self.assertTrue(all(f['access']=='retrospective' and f['available_ms'] is None for f in d['facts']))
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
