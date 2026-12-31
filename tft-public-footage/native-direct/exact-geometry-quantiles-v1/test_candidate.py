import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import numpy as np
from PIL import Image
from hud_roi_quantiles_v1 import tiny_contrast,candidate_boxes_exact
from lowres_exact_geometry import candidate_boxes_fast

class TestContrast(unittest.TestCase):
    def checkq(self,q):
        a=tiny_contrast(q);b=float(np.quantile(q,.95)-np.quantile(q,.1))
        if np.isnan(b):self.assertTrue(np.isnan(a))
        else:self.assertEqual(a.hex(),b.hex())
    def test_all_sizes(self):
        rng=np.random.default_rng(36537)
        for n in range(1,1651):
            self.checkq(rng.integers(0,256,n,dtype=np.uint8).astype('f')/255)
    def test_strides_ties_and_edges(self):
        rng=np.random.default_rng(631)
        for q in [np.zeros((25,49),'f'),np.ones((25,49),'f'),np.repeat([.125,.25,.375,.875],9).astype('f'),np.array([np.nan,1],'f'),rng.random((42,65),dtype='f')[::2,::3],np.arange(1700,dtype='f'),np.arange(56,dtype='d')]:
            self.checkq(q)
    def test_proposal_records(self):
        rng=np.random.default_rng(9454)
        for field in ['phase.round_raw','economy.gold','lobby.level']:
            for canvas in [rng.integers(0,256,(100,140,3),dtype=np.uint8), np.full((100,140,3),185,np.uint8),rng.choice(np.array([10,99,200],np.uint8),(100,140,3))]:
                im=Image.fromarray(canvas);args=(im,field,[[52,42,67,53],[38,40,64,51]],[20,20,130,80])
                self.assertEqual(candidate_boxes_fast(*args),candidate_boxes_exact(*args))
