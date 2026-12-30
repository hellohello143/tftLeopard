import json,tempfile,pathlib,unittest,sqlite3
from fractions import Fraction
import native_annotation as n
from vision import pix
D=n.BASE/'vision'/'fixture'
class NativeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.t=pathlib.Path(self.tmp.name);self.db=self.t/'rights.sqlite'
        g=n.read(D/'grant.json');self.conn=n.ingest.connect(self.db);n.ingest.register(self.conn,D/'fixture.mkv',D/'grant.json',D/'permission.txt')
        self.plan=[{'grant_id':g['grant_id'],'media_sha256':g['media_sha256'],'creator_group':'fixtureCreator','match_group':'fixtureMatch','rights_review_id':'fixture-declaration','evidence_review_status':'verified','split':'fixture_smoke','media_path':str(D/'fixture.mkv')}]
    def tearDown(self):
        self.conn.close();self.tmp.cleanup()
    def annotate_fixture(self,review):
        rows=n.read(review/'review-inputs.json');ground={x['elapsed_us']:x for x in n.read(D/'ground_truth.json')}
        templates=n.read(review/'label-template.json');base=Fraction(rows[0]['pts'])*Fraction(rows[0]['time_base'])
        profile=n.read(D/'calibration.json')
        for x in templates:
            t=round((Fraction(x['pts'])*Fraction(x['time_base'])-base)*1000000);g=ground[t]
            seg=next((z for z in profile['segments'] if z['start_us']<=t<z['end_us']),profile['segments'][0])
            fields=[f for f in seg['fields'] if f['field']=='fixture.counter_text'];field=fields[0] if fields else profile['segments'][0]['fields'][0]
            vp=pix(seg['viewport'],[0,0,*x['frame_size']]);box=pix(field['rect'],vp)
            x.update(roi_xyxy_native=box,visibility='visible' if g['counter_text'] is not None else 'hidden',value=g['counter_text'],pixel_aspect_restore=1.0,reviewer_id='fixture_declared_truth_not_gameplay',review_note='Ground truth from generated fixture specification; not a human/gameplay annotation.')
        labels=self.t/'fixture-labels.json';n.dump(labels,templates);return labels
    def test_fixture_native_sampling_and_freeze(self):
        rev=self.t/'review';rows=n.sampling(self.plan,self.db,rev,.04,fixture_only=True)
        self.assertEqual(len(rows),7)
        labels=self.annotate_fixture(rev)
        records=n.freeze(self.plan,self.db,rev,labels,self.t/'frozen',True)
        self.assertEqual(len(records),7);self.assertEqual(sum(x['visibility']=='visible' for x in records),4)
        self.assertFalse(n.read(self.t/'frozen'/'freeze-report.json')['train_ready'])
        self.assertTrue(all('value' not in r and 'visibility' not in r for r in n.read(self.t/'frozen'/'prediction-inputs.json')))
    def test_cannot_use_fixture_real_training(self):
        real=[{**self.plan[0],'split':'train'}]
        with self.assertRaisesRegex(ValueError,'no active scope'):n.preflight(real,self.db)
    def test_wrong_digest(self):
        with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'):n.preflight([{**self.plan[0],'media_sha256':'0'*64}],self.db,True)
    def test_unverified_rights(self):
        with self.assertRaisesRegex(ValueError,'verified visual rights'):n.preflight([{**self.plan[0],'evidence_review_status':'pending'}],self.db,True)
    def test_revoked_grant(self):
        self.conn.execute('UPDATE grantlog SET revoked=? WHERE id=?',(n.ingest.utc(),self.plan[0]['grant_id']));self.conn.commit()
        with self.assertRaisesRegex(ValueError,'no active'):n.preflight(self.plan,self.db,True)
    def test_prediction_in_annotation_rejected(self):
        rev=self.t/'review';n.sampling(self.plan,self.db,rev,.04,fixture_only=True)
        p=self.annotate_fixture(rev);labels=n.read(p);labels[0]['prediction']='42';n.dump(p,labels)
        with self.assertRaisesRegex(ValueError,'must not contain model predictions'):n.freeze(self.plan,self.db,rev,p,self.t/'bad',True)
if __name__=='__main__':unittest.main(verbosity=2)
