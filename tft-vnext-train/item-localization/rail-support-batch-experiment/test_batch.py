"""Generated exact feature and score-input tests; no imagery."""
import sys,unittest
from pathlib import Path
import numpy as np
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"tft-vnext-train"/"item-localization"/"slot_discovery.py").is_file())
BASE=ROOT/"tft-vnext-train"/"item-localization"/"rail-support-experiment"
if not (BASE/"support.py").is_file():BASE=ROOT/"tft-progress"/"current-item-rail-support-2027-01-01-1426"
sys.path.insert(0,str(BASE))
from support import candidates
from support_batch import candidates_batch

class Exact(unittest.TestCase):
    def check(self,im,hints):
        args=(im,[0,0,im.shape[1],im.shape[0]],12.5,lambda *a:hints[12:],lambda *a,**kw:hints[:12])
        orig,x=candidates(*args);batch,y=candidates_batch(*args)
        self.assertEqual(orig,batch)
        self.assertEqual((x.shape,x.dtype,x.tobytes()),(y.shape,y.dtype,y.tobytes()))
    def test_empty(self):
        self.check(np.zeros((36,58,3),dtype=np.uint8),[])
    def test_flat_boundary_padding(self):
        hints=[{"hint_xyxy":[0,0,11,15],"geometric_edge_score":.2},
               {"hint_xyxy":[46,22,58,36],"geometric_edge_score":.31}]
        self.check(np.full((36,58,3),35,dtype=np.uint8),hints)
    def test_random_varied_sizes(self):
        rng=np.random.default_rng(91)
        for _ in range(16):
            im=rng.integers(0,256,(100,120,3),dtype=np.uint8);hints=[]
            for j in range(24):
                x,y=map(int,rng.integers((0,0),(104,84)));s=int(rng.integers(5,15))
                hints.append({"hint_xyxy":[x,y,x+s,y+s],"geometric_edge_score":.192})
            self.check(im,hints)
if __name__=="__main__":unittest.main()

