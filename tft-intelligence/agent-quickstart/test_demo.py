"""Executable generated metadata walkthrough tests."""
import json
from pathlib import Path
import tempfile
import unittest
import demo

class Demo(unittest.TestCase):
    def test_published_source_pins(self):
        self.assertEqual(demo.check_pins(demo.ROOT),18)
    def test_missing_source_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises((ValueError,OSError)):demo.check_pins(Path(tmp))
    def test_fixed_command_allowlist(self):
        with self.assertRaises(ValueError):demo.call(demo.ROOT,"/tmp/untrusted-script.py")
    def test_actual_generated_cli_chain(self):
        z=demo.route_demo()
        self.assertEqual(z["terminal_coverage_candidate_count"],1)
        self.assertEqual(z["terminal_decision_candidates"],0)
        self.assertEqual(z["static_alignment_status"],"blocked")
        self.assertEqual(z["field_availability"]["requested_fields_without_assertions"],2)
        self.assertEqual(z["annotation_fields_requiring_receipt_or_collection"],4)
        self.assertEqual(z["terminal_payloads_read"],0)
        self.assertEqual(z["entity_rows_read"],0)
        self.assertFalse(z["actual_evidence_validated"])
        self.assertFalse(z["actual_rights_verified"])
        self.assertFalse(z["temporal_or_model_qualified"])
        s=json.dumps(z)
        self.assertNotIn("a"*64,s)
        self.assertNotIn("fixture-static.sqlite",s)

if __name__=="__main__":unittest.main()
