"""Synthetic aggregate schema fixtures only, not qualification evidence."""
import unittest
from evaluate_gate_v21 import assess
from test_evaluate_gate_v2 import fixture
def extended():
    r=fixture();r.update(match_frame_count_histogram={'5':20},creator_player_frame_count_histogram={'20':5},group_concentration_audit_verified=True);r['warm_full_frame_timing'].update(calls_per_source_frame_histogram={'1':100},balanced_timing_trace_verified=True);return r
class TestGateV21(unittest.TestCase):
    def test_exact_complete_fixture(self):self.assertTrue(assess(extended())['qualified'])
    def test_hardware_repeats_balanced(self):
        r=extended();r['warm_full_frame_timing'].update(calls=1000,calls_per_source_frame_histogram={'10':100});self.assertTrue(assess(r)['qualified'])
    def test_repeats_overweight_easy_frame(self):
        r=extended();r['warm_full_frame_timing'].update(calls=1000,calls_per_source_frame_histogram={'1':99,'901':1});self.assertFalse(assess(r)['qualified'])
    def test_concentrated_creator(self):
        r=extended();r['creator_player_frame_count_histogram']={'41':1,'15':3,'14':1};self.assertFalse(assess(r)['qualified'])
    def test_concentrated_match(self):
        r=extended();r['match_frame_count_histogram']={'24':1,'4':19};self.assertFalse(assess(r)['qualified'])
    def test_missing_distribution_evidence(self):self.assertFalse(assess(fixture())['qualified'])
    def test_mismatch_histogram_and_bad_types(self):
        for h in ({'5':19},{'04':20},{'5':True},{'0':20},{'5':-20},{5:20},{}):
            r=extended();r['match_frame_count_histogram']=h;self.assertFalse(assess(r)['qualified'])
if __name__=='__main__':unittest.main()
