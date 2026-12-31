import copy,tempfile,unittest
from pathlib import Path
from compare import freeze,checked_plan,barrier,arms_in_order,command,sha,dump
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.sp=self.root/'splits';self.sp.mkdir();self.src=self.root/'src';self.src.mkdir();self.receipt=self.sp/'receipt.json';self.output=self.root/'plan.json'
        self.r=dict(version='tft-body-sealed-split/2.0',training_backend='torchvision_fasterrcnn_no_ignored_regions',dataset_scope='generated_only',dataset_manifest_sha256='b'*64,split_policy='creator_disjoint',splits={k:dict(sha256='a'*64,frames=2,bodies=1,negative_frames=1,authorized_real_frames=0,generated_frames=2) for k in ('train','calibration','locked_test')})
        dump(self.receipt,self.r)
    def tearDown(self):self.tmp.cleanup()
    def setup_plan(self):return freeze(self.sp,self.src,sha(self.receipt),self.root/'run',self.output)
    def test_plan_without_locked_file(self):
        p=self.setup_plan();q,pd=checked_plan(self.output,sha(self.output));self.assertEqual(p,q)
        self.assertFalse((self.sp/'locked_test.json').exists());self.assertEqual(len(list(arms_in_order(q))),3)
        for arm,seed in arms_in_order(q):
            args=command(q,arm,seed,'train');self.assertIn('--max-steps',args);self.assertEqual(args[args.index('--max-steps')+1],'1')
            self.assertNotIn('--init-checkpoint',args)
            if arm=='center_stride8':self.assertIn('--max-source-side',args)
            else:self.assertIn('--anchor-profile',args)
    def test_real_gate_and_missing_threshold(self):
        self.r['dataset_scope']='authorized_real_evaluation'
        for row in self.r['splits'].values():row['generated_frames']=0;row['authorized_real_frames']=2
        path=self.sp/'real.json';dump(path,self.r);path.replace(self.receipt)
        with self.assertRaisesRegex(ValueError,'explicit opt-in'):self.setup_plan()
        p=freeze(self.sp,self.src,sha(self.receipt),self.root/'run',self.output,allow_real=True)
        with self.assertRaisesRegex(ValueError,'explicit opt-in'):checked_plan(self.output,sha(self.output))
        rows=[dict(arm=a,seed=s,status='no_valid_detection_threshold' if i==0 else 'calibrated_candidate_threshold') for i,(a,s) in enumerate(arms_in_order(p))]
        self.assertFalse(barrier(p,sha(self.output),rows)['locked_allowed'])
    def test_incomplete_barrier(self):
        p=self.setup_plan()
        with self.assertRaisesRegex(ValueError,'incomplete'):barrier(p,sha(self.output),[])
    def test_tampered_plan(self):
        p=self.setup_plan();p['setup']['updates']=99;alt=self.root/'tampered.json';dump(alt,p)
        with self.assertRaisesRegex(ValueError,'setup not frozen'):checked_plan(alt,sha(alt))
    def test_receipt_hash_mismatch(self):
        with self.assertRaisesRegex(ValueError,'digest|mismatch'):freeze(self.sp,self.src,'f'*64,self.root/'run',self.output)
if __name__=='__main__':unittest.main()
