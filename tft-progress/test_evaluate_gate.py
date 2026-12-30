import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from evaluate_gate import assess
class TestGate(unittest.TestCase):
    def baseline(self):
        return dict(source_scope="real_heldout",readable_fields=1000,correct_fields=950,
                    incorrect_fields=0,abstained_readable_fields=50,hidden_fields=100,
                    hidden_false_accepts=0,timed_frames=1000,p95_warm_full_frame_hud_ms=100,
                    independent_match_creator_split_verified=True,
                    model_and_truth_frozen_before_evaluation=True,
                    full_frame_scene_layout_ocr_fusion_timed=True,
                    representative_target_layout_and_patch_verified=True)
    def test_exact_thresholds(self): self.assertTrue(assess(self.baseline())["qualified"])
    def test_abstentions_count(self):
        r=self.baseline()|dict(correct_fields=949,abstained_readable_fields=51)
        a=assess(r);self.assertFalse(a["qualified"]);self.assertEqual(a["selective_precision"],1.0)
    def test_crop_only_latency(self):
        r=self.baseline()|dict(full_frame_scene_layout_ocr_fusion_timed=False,p95_warm_full_frame_hud_ms=1)
        self.assertFalse(assess(r)["qualified"])
    def test_synthetic_scope_and_unknown_source(self):
        r=self.baseline()|dict(source_scope="synthetic",independent_match_creator_split_verified=False)
        self.assertFalse(assess(r)["qualified"])
    def test_hidden_accept_and_no_hidden(self):
        self.assertFalse(assess(self.baseline()|dict(hidden_false_accepts=1))["qualified"])
        self.assertFalse(assess(self.baseline()|dict(hidden_fields=0))["qualified"])
    def test_bad_counts(self):self.assertFalse(assess(self.baseline()|dict(correct_fields=1001))["qualified"])
    def test_high_latency(self):self.assertFalse(assess(self.baseline()|dict(p95_warm_full_frame_hud_ms=100.01))["qualified"])
    def test_missing_input(self):self.assertFalse(assess({})["qualified"])

    def test_precision_includes_hidden_false_accepts(self):
        report = self.baseline() | {"hidden_false_accepts": 1}
        result = assess(report)
        self.assertEqual(result["selective_precision"], 950 / 951)
        self.assertEqual(result["readable_field_coverage"], 0.95)
        self.assertFalse(result["qualified"])

    def test_invalid_counts_do_not_emit_impossible_ratios(self):
        result = assess(self.baseline() | {"correct_fields": 1001})
        self.assertIsNone(result["readable_field_correctness"])
        self.assertIsNone(result["selective_precision"])

    def test_all_withheld(self):
        result = assess(self.baseline() | {"correct_fields": 0, "abstained_readable_fields": 1000})
        self.assertIsNone(result["selective_precision"])
        self.assertEqual(result["readable_field_coverage"], 0)
        self.assertEqual(result["readable_field_correctness"], 0)

    def test_cli_exit_status_and_duplicate_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            cmd = [sys.executable, str(Path(__file__).with_name("evaluate_gate.py")), str(path)]
            path.write_text(json.dumps(self.baseline()))
            self.assertEqual(subprocess.run(cmd + ["--require-qualified"], capture_output=True).returncode, 0)
            path.write_text(json.dumps(self.baseline() | {"hidden_false_accepts": 1}))
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            run = subprocess.run(cmd + ["--require-qualified"], capture_output=True)
            self.assertEqual(run.returncode, 1)
            self.assertFalse(json.loads(run.stdout)["qualified"])
            for bad in ('{"correct_fields": 1, "correct_fields": 2}', '[]', '{'):
                path.write_text(bad)
                self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
