"""Training fences and prediction noninterference without external image pixels."""
import unittest,tempfile,pathlib,json
import numpy as np
import finetune_stills as f
class TestStillTraining(unittest.TestCase):
    def fake(self,digest='a'*64,license='CC-BY-4.0'):
        return dict(source_sha256=digest,local_name='not-needed.jpg',source_split='train',source_revision='bb86f9450fffa8b0ad4a012b9c41ef7487341aa7',source_license=license,date_group='test-group',split='train',field='lobby.level',roi_xyxy=[90,518,125,537],manual_ground_truth=4,manual_visibility='visible')
    def test_reject_prior_diagnostic_before_opening_image(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'manifest.json';h=pathlib.Path(d)/'exclude.json';f.dump(h,['b'*64]);f.dump(p,[self.fake('b'*64)])
            with self.assertRaisesRegex(ValueError,'prior diagnostic source excluded'):f.load_rows(p,d,[h])
    def test_reject_unreviewed_license_before_media(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'manifest.json';h=pathlib.Path(d)/'exclude.json';f.dump(h,['b'*64]);f.dump(p,[self.fake(license='unknown')])
            with self.assertRaisesRegex(ValueError,'unreviewed source'):f.load_rows(p,d,[h])
    def test_prior_hash_manifest_required(self):
        with self.assertRaisesRegex(ValueError,"explicit caller-provided"):f.forbidden_hashes([])
    def test_hidden_and_unreadable_targets(self):
        self.assertEqual(f.target({'manual_visibility':'hidden'}),[f.o.BLANK,f.o.BLANK,f.o.BLANK,0])
        self.assertIsNone(f.target({'manual_visibility':'unreadable'}))
    def test_prediction_ignores_and_excludes_ground_truth(self):
        _,p,t,thr=f.pretrain('lobby.level');row=self.fake()
        a=f.infer([row],np.zeros((1,f.o.ND),np.float32),p,t,thr,'lobby.level')[0]
        b=f.infer([{**row,'manual_ground_truth':9,'manual_visibility':'hidden','visibility':'hidden','value':9}],np.zeros((1,f.o.ND),np.float32),p,t,thr,'lobby.level')[0]
        self.assertEqual(a,b)
        self.assertNotIn('manual_ground_truth',a);self.assertNotIn('manual_visibility',b);self.assertNotIn('visibility',b)
if __name__=='__main__':unittest.main(verbosity=2)
