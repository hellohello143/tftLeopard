import unittest
import numpy as np
from audit import max_coverage,center_case,module
class Tests(unittest.TestCase):
    def test_eligible_maximum_vs_conflict(self):
        self.assertEqual(max_coverage([[1,0],[1,0]]),1)
        self.assertEqual(max_coverage([[1,1],[1,0]]),2)
        self.assertEqual(max_coverage(np.zeros((2,3),bool)),0)
    def test_center_collision_and_tiny(self):
        m=module('center_test','supervised-center-head');m.backend()
        a=center_case([[96,96,98,98],[100,100,102,102]])
        self.assertFalse(a['target_encoder_accepts']);self.assertEqual(a['unique_slots'],1)
        b=center_case([[10,10,11,11]])
        self.assertTrue(b['target_encoder_accepts']);self.assertEqual(b['midpoint_ltrb_feasible'],0);self.assertEqual(b['offset_size_roundtrip_exact_float'],1)
    def test_forced_match_conflict(self):
        m=module('anchor_test','supervised-body-anchor-ablation');torch,_=m.backend()
        from torchvision.models.detection._utils import Matcher
        q=torch.tensor([[.10,.10],[.20,.20]])
        ret=Matcher(.7,.3,allow_low_quality_matches=True)(q)
        self.assertEqual(ret.tolist(),[1,1]) # both GT best ties available, actual all-match choice loses GT0.
        self.assertEqual(max_coverage(np.ones((2,2),bool)),2)
    def test_subpixel_clamp(self):
        m=module('center_test2','supervised-center-head');m.backend()
        a=center_case([[100.201,100.301,100.206,100.307]])
        self.assertEqual(a['reviewed_integer_geometry_count'],0);self.assertEqual(a['decoder_log_size_within_clamp'],0)
if __name__=='__main__':unittest.main()
