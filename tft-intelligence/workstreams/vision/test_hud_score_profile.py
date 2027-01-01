import unittest
from hud_score import score
from hud_score_profile import SCHEMA, score_profile
class ProfileScoreTests(unittest.TestCase):
    def setUp(self):
        self.a='a'*64;self.c='c'*64
        self.truth=dict(asset_sha256=self.a,fields=['gold'],samples=[dict(pts=i,time_base='1/1000',labels={'gold':str(i)}) for i in range(2)])
        self.rows=[dict(asset_sha256=self.a,pts=i,time_base='1/1000',observations=[dict(field='gold',status='machine_candidate',value=str(i))],calibration_sha256=self.c,source_class='synthetic_fixture',schema_version=SCHEMA) for i in range(2)]
    def test_same_context_exact(self):
        old=score(self.rows,self.truth);new=score_profile(iter(self.rows),self.truth,self.c,'synthetic_fixture')
        self.assertEqual(old,{k:new[k] for k in old});self.assertFalse(new['qualification'])
    def test_mixed_context_and_missing_calibration(self):
        for k,v in [('calibration_sha256','d'*64),('source_class','authorized_gameplay'),('schema_version','tft-vision/0.3.0'),('calibration_sha256',None)]:
            mixed=[self.rows[0],dict(self.rows[1],**{k:v})]
            with self.subTest(key=k,value=v):
                self.assertEqual(score(mixed,self.truth)['totals']['accuracy'],1.)
                with self.assertRaises(ValueError): score_profile(iter(mixed),self.truth,self.c,'synthetic_fixture')
if __name__=='__main__':unittest.main()
