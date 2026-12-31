"""Generated exact scalar/ROI contract tests; no source media."""
import hashlib,unittest
from pathlib import Path
import hud_benchmark_contract_v1 as c
import local_hud_benchmark_v22 as r
class TestImmutableContract(unittest.TestCase):
    def test_adapter_exact_bytes_for_runner_pin(self):
        self.assertEqual(hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest(),r.CONTRACT_SHA256)
    def test_sha_and_strict_types(self):
        self.assertTrue(c.valid_sha('a'*64));self.assertFalse(c.valid_sha('A'*64));self.assertFalse(c.valid_sha(True));self.assertFalse(c.exact_equal(True,1))
        with self.assertRaises(ValueError):c.ensure(False,'fixture')
    def test_field_grammar_and_numeric_bounds(self):
        phase,level,gold=c.FIELDS
        for v in ('1-1','10-12',None):self.assertTrue(c.value_valid(phase,v))
        for v in ('0-1','2-0','2:1','x',2,True):self.assertFalse(c.value_valid(phase,v))
        for f,valid,invalid in ((level,(1,20,None),(0,21,True,'5')),(gold,(0,999999,None),(-1,1000000,False,'5'))):
            for v in valid:self.assertTrue(c.value_valid(f,v))
            for v in invalid:self.assertFalse(c.value_valid(f,v))
    def test_roi_true_source_bounds_and_no_bool(self):
        self.assertTrue(c.roi_valid([0,0,16,10],16,10))
        for b in ([0,0,17,10],[0,0,0,10],[True,0,4,4],[0,-1,4,4],[0,0,1.5,4],None):self.assertFalse(c.roi_valid(b,16,10))
if __name__=='__main__':unittest.main()
