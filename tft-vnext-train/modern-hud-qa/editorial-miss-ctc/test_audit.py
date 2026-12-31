import unittest
from pathlib import Path
import numpy as np
from audit import assess, load_pinned, DIRECT
m=load_pinned('marginal',DIRECT/'level-ctc-marginal-audit/marginal.py','618d1271f5e20076458efb0742064d577c6f8a0e3c725c5be32d9921d31f8181')
def parse_level(field,text):
    return int(text) if text.isascii() and text.isdigit() else None
class Contract(unittest.TestCase):
    def test_unlisted_nonzero(self):
        v=['','1','2','3','4','5','6','7']
        p=np.array([[.03,.45,.22,.13,.09,.06,.019999,.000001]])
        decoded,score,s=assess(m,p,v,'level',7,parse_level)
        self.assertEqual(decoded,1);self.assertFalse(s['listed_semantic_match'])
        self.assertFalse(s['canonical_probe_in_finite_set'])
        self.assertAlmostEqual(s['canonical_probe_marginal'],1e-6)
    def test_guard_not_rewritten(self):
        p=np.array([[.01,.89,.10]])
        decoded,score,s=assess(m,p,['','1','2'],'level',1,parse_level)
        self.assertTrue(s['greedy_parses_correct'])
        self.assertFalse(s['greedy_guard_passes'])
    def test_no_forcing(self):
        p=np.array([[.01,.51,.48]])
        decoded,score,s=assess(m,p,['','1','2'],'level',2,parse_level)
        self.assertEqual(decoded,1);self.assertTrue(s['listed_semantic_match'])
        self.assertFalse(s['listed_semantic_top_mass_matches'])
        self.assertTrue(s['greedy_error_correct_candidate_in_finite_set'])
    def test_duplicate_symbols(self):
        with self.assertRaises(ValueError):
            assess(m,np.array([[.01,.50,.49]]),['','1','1'],'level',1,parse_level)
