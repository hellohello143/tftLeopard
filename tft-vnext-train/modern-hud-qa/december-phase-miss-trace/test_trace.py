import unittest
from trace import selector, frac_in_field, complete_in_field, verdict
def a(v,score,eligible=True):
    return {'eligible':eligible,'readback':{'value':v},'geometry_score':score}
class Contract(unittest.TestCase):
    def test_conflicts_abstain(self):
        self.assertIsNone(selector([a('1-2',.4),a('1-3',.99)]))
    def test_ineligible_does_not_influence(self):
        self.assertEqual(selector([a('1-2',.4),a('1-3',.99,False)]),'1-2')
    def test_unknown_does_not_impute(self):
        self.assertIsNone(selector([a(None,.99)]))
    def test_box_approx(self):
        self.assertFalse(complete_in_field([0,0,3,3],[1,1,4,4]))
        self.assertAlmostEqual(frac_in_field([0,0,3,3],[1,1,4,4]),4/9)
    def test_typed_exact(self):
        self.assertEqual(verdict(None,'3-4'),'abstain')
        self.assertEqual(verdict('3-4','3-4'),'exact')
