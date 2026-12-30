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
if __name__=="__main__":unittest.main()
