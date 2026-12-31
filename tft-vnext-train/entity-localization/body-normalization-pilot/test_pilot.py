import tempfile,unittest,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from pilot import plan,compact_hash
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.rows=[]
        for i in range(5):
            size=(640,360) if i>=3 else (1280,720)
            img=Image.fromarray(np.random.default_rng(i).integers(0,256,(size[1],size[0],3),dtype=np.uint8));f=self.root/f'{i}.png';img.save(f)
            self.rows.append(dict(id=f'r{i}',sha256=hashlib.sha256(f.read_bytes()).hexdigest(),file=f.name,creator_group=f'c{i}',recording_group=f'v{i}',match_group=f'm{i}',duplicate_group=f'd{i}',delivered_size=list(size),rights=dict(basis='authorized_private_diagnostic',analysis_allowed=True,redistribute_allowed=False,permission_reference='generated fixture only',reviewed_by='fictional steward',scope_note='generated contract fixture'),provenance=dict(status='current_set_nonqualifying_development',source_locator='fictional',set_context_evidence='fixture only',reviewed_by='fixture',source_family_evidence='fixture',capture_native_verified=False,current_live_verified=False),observation_hints=dict(crowding='sparse' if i%2 else 'crowded',arena_skin_group=f'fixture-{i}')))
        self.d=dict(version='tft-body-normalization-pilot-candidates/1.0',steward_reference='generated fixture',rows=self.rows)
        self.prior=dict(version='tft-body-pilot-exclusions/1.0',scope='all_prior_model_development_and_evaluation_sources',steward_reference='fictional prior registry',rows=[])
    def tearDown(self):self.tmp.cleanup()
    def go(self):return plan(self.d,self.prior,self.root,{'paired_1280':2,'lowres_context':2})
    def test_source_diverse_and_deterministic(self):
        a=self.go();self.assertEqual(a,self.go());self.assertEqual(len(a['requests']),4);self.assertFalse(a['qualifying_live']);self.assertEqual(a['labels_created'],0)
        for row in a['requests']:self.assertEqual(row['regions'],['board','bench']);self.assertEqual(row['independent_reviewers_required'],2);self.assertNotIn('observation_hints',row)
    def test_prior_group_and_rights_exclusion_without_read(self):
        x=self.rows[0];self.prior['rows']=[dict(sha256='a'*64,creator_group=x['creator_group'],recording_group='p1',match_group='p2',duplicate_group='p3',dhash64='0000000000000000')]
        (self.root/x['file']).unlink()
        y=self.rows[1];y['rights']['analysis_allowed']=False;(self.root/y['file']).unlink()
        q=self.go();self.assertEqual(q['excluded'],{'prior_source_or_group':1,'analysis_rights_unapproved':1})
        self.assertEqual(q['private_steward_summary']['paired_1280']['shortfall'],1)
    def test_perceptual_prior_exclusion(self):
        x=self.rows[0]
        with Image.open(self.root/x['file']) as im:d=compact_hash(im)
        self.prior['rows']=[dict(sha256='a'*64,creator_group='p0',recording_group='p1',match_group='p2',duplicate_group='p3',dhash64=f'{d:016x}')]
        q=self.go();self.assertEqual(q['excluded']['possible_prior_near_duplicate'],1)
    def test_group_reuse_and_provenance(self):
        self.rows[1]['creator_group']=self.rows[0]['creator_group'];self.rows[2]['provenance']['status']='unverified';(self.root/self.rows[2]['file']).unlink()
        q=self.go();self.assertEqual(q['excluded']['provenance_unconfirmed'],1);self.assertEqual(q['private_steward_summary']['paired_1280']['selected'],1)
    def test_raster_mismatch(self):
        self.rows[0]['delivered_size']=[640,360]
        with self.assertRaisesRegex(ValueError,'dimension mismatch'):self.go()
    def test_bad_registry(self):
        self.prior['scope']='unknown'
        with self.assertRaisesRegex(ValueError,'prior exclusion'):self.go()
if __name__=='__main__':unittest.main()
