import copy, json, unittest
from ontology import HERE, CATALOG, CONTRACT, FIELDS, history, load, validate, value_ok

class TestOntology(unittest.TestCase):
 def setUp(self): self.rows=load(HERE/'fixtures.jsonl')
 def test_catalog(self):
    self.assertEqual(len(CATALOG),len(FIELDS)); self.assertEqual(len(FIELDS),359)
    self.assertEqual(len({f['domain'] for f in CATALOG}),21)
    src={s['id'] for s in CONTRACT['sources']}; sc={s['id'] for s in CONTRACT['rulesets']}
    for f in CATALOG:
        self.assertIn(f['type'],CONTRACT['types']);self.assertIn(f['role'],CONTRACT['roles']);self.assertIn(f['method'],CONTRACT['modes']);self.assertIn(f['scope'],sc)
        self.assertTrue(f['source_ids']);self.assertTrue(set(f['source_ids'])<=src);self.assertGreater(len(f['definition']),15)
    for c in json.loads((HERE/'patch_cases.json').read_text()):
        self.assertIn(c['source'],src);self.assertIn(c['ruleset'],sc)
 def test_positive(self): self.assertEqual(validate(self.rows),[])
 def test_cutoff(self):
    self.assertEqual([r['id'] for r in history(self.rows,'fixture-segment-a','slot-1',2250,True)],['g1','s1'])
    self.assertEqual({r['id'] for r in history(self.rows,'fixture-segment-a','slot-1',8500,True)},{'g1','s1','g2','gd'})
 def test_never_synthetic_default(self):self.assertEqual(history(self.rows,'fixture-segment-a','slot-1',8500),[])
 def test_forbidden(self):
    self.rows[6].update(status='observed',method='hud',value=['x']);self.assertTrue(validate(self.rows))
 def test_cannot_antidate_receipt(self):
    self.rows[2]['available_ms']=2000;self.assertTrue(validate(self.rows))
 def test_zero_is_known(self):
    self.rows[0]['value']=0;self.assertEqual(validate(self.rows),[])
    self.rows[0]['value']=None;self.assertTrue(validate(self.rows))
 def test_illtyped(self):
    self.rows[0]['value']=False;self.assertTrue(validate(self.rows))
    self.assertFalse(value_ok('frac',float('nan')));self.assertFalse(value_ok('point',[2,1]))
 def test_no_missing_parent(self):
    self.rows[3]['depends_on']=['lost'];self.assertTrue(validate(self.rows))
 def test_no_cross_pov(self):
    self.rows[3]['depends_on']=['cg'];self.assertTrue(validate(self.rows))
 def test_no_cycles(self):
    self.rows[3]['depends_on']=['gd'];self.assertTrue(validate(self.rows))
 def test_no_adjudicated_future_input(self):
    self.rows[3].update(available_ms=2500,evidence_until_ms=2500,depends_on=['a1'])
    self.assertEqual(validate(self.rows),[])
    self.assertNotIn('gd',[r['id'] for r in history(self.rows,'fixture-segment-a','slot-1',8500,True)])
 def test_confidence_is_not_unsourced(self):
    self.rows[0]['confidence']=.9;self.assertTrue(validate(self.rows))
 def test_known_evidence_required(self):
    self.rows[0]['evidence']=[];self.assertTrue(validate(self.rows))
 def test_duplicate_id(self):
    self.rows.append(copy.deepcopy(self.rows[0]));self.assertTrue(validate(self.rows))
 def test_missing_no_sentinel(self):
    del self.rows[6]['missing_reason'];self.assertTrue(validate(self.rows))
 def test_summary_wall_clock(self):
    self.rows[-1]['external_available_utc']='2026-12-30T17:00:00';self.assertTrue(validate(self.rows))
 def test_empty_vs_occluded(self):
    self.rows[1]['value']=False;self.assertEqual(validate(self.rows),[])
    self.rows[1].update(status='unknown',missing_reason='occluded',value=False);self.assertTrue(validate(self.rows))
 def test_stale_is_history_only(self):
    self.rows[0]['valid_until_ms']=1100;self.assertEqual(validate(self.rows),[])
    self.assertIn('g1',[r['id'] for r in history(self.rows,'fixture-segment-a','slot-1',1600,True)])
if __name__=='__main__':unittest.main()
