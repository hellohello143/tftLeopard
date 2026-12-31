import copy,tempfile,unittest
from pathlib import Path
from fixtures import create
from budget_triage import plan,SPLITS
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.d,self.h=create(self.root);self.b=dict(train=80,calibration=50,locked_test=50)
    def tearDown(self):self.tmp.cleanup()
    def go(self):return plan(self.d,self.h,self.root,self.b,20261231,True)
    def test_deterministic_budget_and_diversity(self):
        q=self.go();self.assertEqual(q,self.go())
        costs={v['source_id']:v['estimated_minutes'] for v in self.h['rows']}
        for p in SPLITS:
            jobs=q['review_queue'][p];a=q['private_steward_summary'][p];b=q['private_control_summary'][p]
            self.assertEqual(sum(costs[x['source_id']] for x in jobs),a['estimated_spent_minutes'])
            self.assertLessEqual(a['estimated_spent_minutes'],self.b[p]);self.assertLessEqual(b['estimated_spent_minutes'],self.b[p]);self.assertEqual(len({x['source_id'] for x in jobs}),len(jobs))
            self.assertTrue(all(set(x)=={'source_id','source_sha256','request'} for x in jobs))
        self.assertGreater(q['private_steward_summary']['train']['possible_empty_control_candidates'],0)
        self.assertGreater(q['private_steward_summary']['train']['hard_hint_requests'],0)
        self.assertEqual(q['training_admitted'],0);self.assertEqual(q['labels_created'],0)
    def test_zero_budget(self):
        self.b=dict(train=0,calibration=0,locked_test=0);q=self.go();self.assertTrue(all(not q['review_queue'][p] for p in SPLITS))
    def test_heldout_machine_forbidden(self):
        q=next(q for q in self.h['rows'] if 'zero_prediction' not in q);q['zero_prediction']='unknown'
        with self.assertRaisesRegex(ValueError,'heldout'):self.go()
    def test_missing_cost_excluded(self):
        row=self.h['rows'].pop(0);q=self.go();self.assertEqual(q['excluded']['missing_cost_estimate'],1)
        self.assertTrue(all(row['source_id']!=x['source_id'] for x in q['review_queue']['train']))
    def test_cost_invalid(self):
        self.h['rows'][0]['estimated_minutes']=0
        with self.assertRaisesRegex(ValueError,'cost'):self.go()
    def test_rights_excluded_without_opening(self):
        r=self.d['sources'][0];r['rights']['training_allowed']=False;(self.root/r['file']).unlink()
        q=self.go();self.assertEqual(q['excluded']['rights_unapproved'],1)
    def test_source_binding(self):
        self.h['rows'][0]['source_sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'exact source'):self.go()
    def test_group_leakage(self):
        self.d['sources'][-1]['match_group']=self.d['sources'][0]['match_group']
        with self.assertRaisesRegex(ValueError,'group leakage'):self.go()
    def test_unknowns_not_negatives(self):
        for h in self.h['rows']:h['empty_control_hint']='unknown'
        q=self.go();self.assertEqual(q['private_steward_summary']['train']['possible_empty_control_candidates'],0)
        self.assertTrue(q['no_automatic_negative'])
if __name__=='__main__':unittest.main()
