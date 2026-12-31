import io,unittest,tempfile
from pathlib import Path
from PIL import Image
import numpy as np
from verify import run,load,rank,E
import sys
sys.path.insert(0,str(E/'silhouette-proposals'));from audit_dev import fixture
class FakeFeature:
 def __init__(self):self.calls=0
 def embed(self,im,b):
    self.calls+=1;z=np.zeros(1024,np.float32);z[0]=b[0]/640;return z
class T(unittest.TestCase):
 def data(self):
    im,_=fixture(900);q=io.BytesIO();im.save(q,format='PNG');return q.getvalue()
 def params(self):
    w=np.zeros(1024,np.float32);w[0]=1;return w,0.,.5
 def test_unknown_no_embedding(self):
    e=FakeFeature();q=run(self.data(),e,self.params(),'unknown');self.assertEqual(e.calls,0);self.assertFalse(q['candidates']);self.assertFalse(q['state_write'])
 def test_rank_cap_and_no_facts(self):
    e=FakeFeature();q=run(self.data(),e,self.params(),'board_verified',8);self.assertLessEqual(len(q['candidates']),8);self.assertGreater(e.calls,0);self.assertFalse(q['state_write']);self.assertIsNone(q['canonical_state'])
    rr=q['candidates'];self.assertEqual([v['verifier_rank_score'] for v in rr],sorted([v['verifier_rank_score'] for v in rr],reverse=True));self.assertTrue(all(v['identity'] is None and v['occupancy']=='unknown' for v in rr))
 def test_thresholded(self):
    q=run(self.data(),FakeFeature(),self.params(),'board_verified',24,True);self.assertTrue(all(v['verifier_rank_score']>=.5 for v in q['candidates']))
 def test_numeric_npz(self):
    with tempfile.TemporaryDirectory() as d:
      p=Path(d)/'generated.npz';w=np.zeros(1024,np.float32);np.savez(p,coef=w,intercept=0.,threshold=.4);self.assertEqual(load(p)[0].shape,(1024,));np.savez(p,coef=np.zeros(3),intercept=0.,threshold=.4);self.assertRaises(ValueError,load,p)
if __name__=='__main__':unittest.main()
