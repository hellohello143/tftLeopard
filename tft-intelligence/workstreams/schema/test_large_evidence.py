import tempfile
from pathlib import Path
import sqlite3
import unittest
from checks import parse
from tftdb import build,open_db,evidence

ROOT=Path(__file__).resolve().parent

class LargeEvidence(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.release=parse(ROOT/'example/release.json')
    def db(self,d):
        dbpath=Path(self.temp.name)/'new.sqlite'
        build(d,dbpath)
        db=open_db(dbpath);self.addCleanup(db.close)
        return db
    def test_fixture_exact(self):
        db=self.db(self.release)
        for typ,k,chain,links in [
            ('fact','item-transition',['item-equip','item-loose','item-transition'],[('item-equip','frame-200'),('item-loose','frame-100')]),
            ('fact','gold-ocr',['gold-ocr'],[('gold-ocr','frame-100')]),
            ('event','evt-equip',['item-equip','item-loose'],[('item-equip','frame-200'),('item-loose','frame-100'),('evt-equip','frame-200')])]:
            result=evidence(db,typ,k)
            self.assertEqual(result['fact_chain'],chain)
            self.assertEqual([(x['claim_id'],x['id']) for x in result['evidence']],links)
            self.assertEqual(result['view'],'research_not_decision_time')
        from checks import Invalid
        with self.assertRaisesRegex(Invalid,'unknown claim'):
            evidence(db,'fact','missing')
    @unittest.skipUnless(hasattr(sqlite3.Connection,'setlimit'),'setlimit requires Python 3.11')
    def test_large_lineage_and_fanout_fixed_parameter_count(self):
        d=self.release
        seed=next(x for x in d['facts'] if x['id']=='item-transition')
        parent=seed['id']
        for i in range(1050):
            k=f'derived-{i:04d}'
            d['facts'].append(dict(seed,id=k))
            d['lineage'].append(dict(id=f'edge-{i:04d}',parent_fact_id=parent,child_fact_id=k,operation='synthetic lineage'))
            d['event_inputs'].append(dict(id=f'input-{i:04d}',event_id='evt-equip',fact_id=k))
            parent=k
        db=self.db(d)
        expected_fact=evidence(db,'fact',parent)
        expected_event=evidence(db,'event','evt-equip')
        self.assertEqual(len(expected_fact['fact_chain']),1053)
        self.assertEqual(len(expected_event['fact_chain']),1053)
        db.close(); db=open_db(Path(self.temp.name)/'new.sqlite'); self.addCleanup(db.close); db.setlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER,999)
        self.assertEqual(evidence(db,'fact',parent),expected_fact)
        self.assertEqual(evidence(db,'event','evt-equip'),expected_event)

if __name__=='__main__':unittest.main()
