"""Exact geometric candidate regression; generated-only."""
import hashlib
import sys
import unittest
from pathlib import Path
import numpy as np
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"tft-vnext-train"/"item-localization"/"slot_discovery.py").is_file())
BASE=ROOT/"tft-vnext-train"/"item-localization"/"rail-lattice-experiment"
if not (BASE/"lattice.py").is_file():BASE=ROOT/"tft-progress"/"current-item-lattice-2027-01-01-1340"
b=(BASE/"lattice.py").read_bytes()
assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()=="22c57c0604d47dbf900ab5d4e7fb1ef02680ab67"
sys.path.insert(0,str(BASE))
from lattice import discover_lattice as baseline
from lattice_vector import discover_lattice as vector

class Exact(unittest.TestCase):
    def same(self,im,box,size,cap=12,cfg=(.15,.08,0.)):
        self.assertEqual(baseline(im,box,size,max_candidates=cap,cfg=cfg),vector(im,box,size,max_candidates=cap,cfg=cfg))
    def test_flat_ties(self):
        for h,w in ((28,130),(130,28),(20,72),(40,100)):
            im=np.full((h,w,3),35,dtype=np.uint8)
            self.same(im,[0,0,w,h],14)
            self.same(im,[0,0,w,h],14,cap=3)
            self.same(im,[0,0,w,h],14,cfg=(.15,.08,.045))
    def test_random_varied_sizes(self):
        rng=np.random.default_rng(222)
        for i in range(180):
            h=int(rng.integers(15,45));w=int(rng.integers(50,190));size=float(rng.integers(8,28));r=np.random.default_rng(i+9000)
            im=r.integers(0,256,(h,w,3),dtype=np.uint8)
            if i%5==0:im[:]=im[0,0]
            if i%2:im=np.ascontiguousarray(im.transpose(1,0,2))
            H,W=im.shape[:2]
            self.same(im,[0,0,W,H],size,cap=3 if i%7==0 else 12)
    def test_clip_and_abstention(self):
        im=np.zeros((10,40,3),dtype=np.uint8)
        self.same(im,[-1,-3,41,11],8)
        self.same(im,[0,0,3,4],8)
        self.same(im,[0,0,40,10],4)
if __name__=="__main__":unittest.main()

