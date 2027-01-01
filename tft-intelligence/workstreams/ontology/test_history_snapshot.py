"""Generated parity and temporal/scope tests for prepared history."""
import copy, unittest
from ontology import HERE, history, load, validate
from history_snapshot import HistorySnapshot

class HistorySnapshotTests(unittest.TestCase):
    def test_existing_fixture_all_boundary_queries(self):
        rows=load(HERE/'fixtures.jsonl');prepared=HistorySnapshot(rows)
        for segment in {r['segment'] for r in rows}|{'other'}:
            for pov in {r['pov'] for r in rows}|{'unknown'}:
                for t in {r['available_ms']+dt for r in rows for dt in (-1,0,1)}|{0,99999}:
                    for allow in (False,True):
                        self.assertEqual(prepared.history(segment,pov,t,allow),history(rows,segment,pov,t,allow))
    def test_transitive_taint_and_cross_pov(self):
        rows=load(HERE/'fixtures.jsonl')
        # Even a non-derived input cannot borrow another POV; and descendants
        # of that otherwise valid input must also be withheld.
        rows[0]['depends_on']=['cg']
        self.assertEqual(validate(rows),[])
        prepared=HistorySnapshot(rows)
        got=prepared.history('fixture-segment-a','slot-1',8500,True)
        self.assertEqual(got,history(rows,'fixture-segment-a','slot-1',8500,True))
        self.assertNotIn('g1',[r['id'] for r in got])
        self.assertNotIn('gd',[r['id'] for r in got])
    def test_invalid_and_snapshot_isolation(self):
        rows=load(HERE/'fixtures.jsonl');prepared=HistorySnapshot(rows)
        args=('fixture-segment-a','slot-1',8500,True)
        original=prepared.history(*args)
        for cutoff in (float("nan"),None,2.0,True):
            with self.assertRaises(ValueError):prepared.history(args[0],args[1],cutoff,True)
        rows[0]['value']=99
        out=prepared.history(*args);out[0]['value']=0;out[0]['evidence'].clear()
        self.assertEqual(prepared.history(*args),original)
        rows[0]['depends_on']=['missing']
        with self.assertRaises(ValueError):HistorySnapshot(rows)

if __name__=='__main__':unittest.main()
