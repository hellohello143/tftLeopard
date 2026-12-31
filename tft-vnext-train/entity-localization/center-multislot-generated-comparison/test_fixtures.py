import tempfile,unittest
from pathlib import Path
from fixtures import create,draw_frame
from learned import preflight
class Tests(unittest.TestCase):
    def test_original_fixture_determinism(self):
        a,x=draw_frame(1000,True,False);b,y=draw_frame(1000,True,False)
        self.assertEqual(a.tobytes(),b.tobytes());self.assertEqual(x,y)
        c,z=draw_frame(1001,True,False);self.assertNotEqual(a.tobytes(),c.tobytes())
        _,n=draw_frame(1000,False,False);self.assertEqual(n,[])
    def test_separate_cohorts_and_admission(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);a,_,_,ra=create(p/'a',False);b,_,_,rb=create(p/'b',True)
            self.assertTrue(set(x['sha256'] for x in a['sources']).isdisjoint(x['sha256'] for x in b['sources']))
            self.assertEqual(ra['dataset_scope'],'generated_only');self.assertEqual(rb['dataset_scope'],'generated_only')
            self.assertEqual(preflight(a,False)['v1_sources_accepted'],60)
            self.assertEqual(preflight(b,True)['v1_sources_refused'],45)
if __name__=='__main__':unittest.main()
