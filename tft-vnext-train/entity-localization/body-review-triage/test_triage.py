import copy,random,tempfile,unittest
from pathlib import Path
from PIL import Image
from triage import plan,SPLITS,VERSION
from intake import draft
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.rows=[];self.h=[]
        for i in range(10):
            rng=random.Random(i);im=Image.new('RGB',(96,64));im.putdata([tuple(rng.randrange(256) for _ in range(3)) for _ in range(96*64)]);p=self.root/f'{i}.png';im.save(p)
            part='train' if i<6 else 'calibration' if i<8 else 'locked_test'
            # Synthetic fixture: only tests the branch behavior for attested real sources.
            r=draft(self.root,[p.name],creator=f'c{i//2}',recording=f'v{i//2}',match=f'm{i//2}',duplicate_family=f'd{i//2}',partition=part)['sources'][0]
            r['rights'].update(basis='explicit_training_license',training_allowed=True,authorization_review_status='explicitly_reviewed',authorization_reviewed_by='test operator',authorization_scope_note='generated test only',permission_reference='fixture only')
            self.rows.append(r)
            self.h.append(dict(source_id=r['id'],source_sha256=r['sha256'],kind='prelabel_observation_hint',scene_hint='other' if i%2 else 'gameplay',empty_control_hint='candidate' if i%2 else 'not_candidate',zone_hint='unknown',crowding_hint='crowded' if i%3==0 else 'unknown'))
        self.d={'version':VERSION,'split_policy':'creator_disjoint','sources':self.rows};self.side={'version':'tft-body-triage-hints/1.0','rows':self.h}
        self.b=dict(train=3,calibration=2,locked_test=2)
    def tearDown(self):self.tmp.cleanup()
    def run_plan(self):return plan(self.d,self.side,self.root,self.b)
    def test_quota_group_blind_jobs(self):
        q=self.run_plan()
        self.assertEqual(q['labels_created'],0);self.assertEqual(q['training_admitted'],0);self.assertTrue(q['no_automatic_negative'])
        self.assertEqual(q,self.run_plan())
        st=q['private_steward_summary']['train'];self.assertEqual(st['selected'],3);self.assertGreaterEqual(st['possible_empty_control_selected'],1);self.assertEqual(st['unique_groups']['match_group'],3)
        for p in SPLITS:
            for job in q['review_queue'][p]:self.assertEqual(set(job),{'source_id','source_sha256','request'})
    def test_rights_exclusion_and_zero_read(self):
        self.rows[0]['rights']['training_allowed']=False;(self.root/'0.png').unlink()
        self.rows[1]['rights']['basis']='generated_original'
        self.rows[2]['partition']='diagnostic_only'
        # Preserve group consistency for deliberately excluded diagnostic fixture.
        self.rows[2].update({k:'isolated' for k in ('creator_group','video_group','match_group','duplicate_group')})
        q=self.run_plan()
        self.assertEqual(q['excluded'],{'rights_unapproved':2,'diagnostic_only':1})
        self.assertTrue(all(self.rows[0]['id']!=j['source_id'] for j in q['review_queue']['train']))
    def test_group_leak(self):
        self.rows[6]['match_group']=self.rows[0]['match_group']
        with self.assertRaisesRegex(ValueError,'group leakage'):self.run_plan()
    def test_heldout_machine_hints_rejected(self):
        self.h[6]['model_disagreement']='high'
        with self.assertRaisesRegex(ValueError,'must not use model'):self.run_plan()
    def test_unknown_not_negative(self):
        self.side['rows']=[]
        q=self.run_plan()
        a=q['private_steward_summary']['calibration']
        self.assertEqual(a['possible_empty_control_selected'],0);self.assertEqual(a['possible_empty_control_shortfall'],1)
        self.assertEqual(a['selected_hint_counts']['empty_control_hint'],{'unknown':2})
    def test_sha_binding(self):
        self.h[0]['source_sha256']='a'*64
        with self.assertRaisesRegex(ValueError,'exact source'):self.run_plan()
    def test_cross_partition_near_duplicates(self):
        # Resize same original to a slightly different file; dHash still agrees.
        im=Image.open(self.root/'0.png');im.save(self.root/'near.png',compress_level=0)
        r=draft(self.root,['near.png'],creator='newcreator',recording='newrec',match='newmatch',duplicate_family='newdup',partition='locked_test')['sources'][0]
        r['rights']=copy.deepcopy(self.rows[0]['rights']);self.rows.append(r)
        with self.assertRaisesRegex(ValueError,'near-duplicate'):self.run_plan()
if __name__=='__main__':unittest.main()
