"""Generated, source-safe regression for the optional per-frame bench geometry cache."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import board_coordinates as board
from test_board_coordinates import fixture, obs, pixel, SHA, SIZE


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


class CachedBenchGeometryTests(unittest.TestCase):
    def test_mixed_candidates_bit_exact_and_edges_reused(self):
        p = fixture(8)
        # Reverse the second polygon's orientation; valid convex geometry remains valid.
        p["bench_slots"][1]["polygon_px"].reverse()
        values = [obs(point, observation_id=str(i), uncertainty_px=1 + i % 8,
                      region_hint=hint)
                  for i, (point, hint) in enumerate([
                      (pixel(1, 3), "board"), (pixel(1, 3), "unknown"),
                      ([465, 591], "near_bench"), ([276, 199], "unknown"),
                      ([437, 590], "unknown"), ([490, 609], "near_bench"),
                      ([254, 185], "far_bench"), ([800, 400], "unknown"),
                      ([276, 199], "far_bench"), ([465, 591], "unknown")])]
        before = deepcopy((p, values))
        with patch.object(board, "_bench_margin_geometry",
                          wraps=board._bench_margin_geometry) as kernel:
            ordinary = board.map_frame(p, SHA, SIZE, values)
            calls_ordinary = kernel.call_count
            kernel.reset_mock()
            cached = board.map_frame(p, SHA, SIZE, values, cache_bench_geometry=True)
            calls_cached = kernel.call_count
        self.assertEqual(canonical(cached), canonical(ordinary))
        self.assertEqual(calls_cached, 2 * len(p["bench_slots"]))
        self.assertGreater(calls_ordinary, calls_cached)
        self.assertEqual((p, values), before)

    def test_empty_and_withheld_calibration_match(self):
        p = fixture()
        for values in ([], [obs(pixel(1, 1)), obs([465, 595], observation_id="bench")]):
            if values:
                next(a for a in p["board"]["anchors"] if a["role"] == "check")["px"][0] += 25
            ordinary = board.map_frame(p, SHA, SIZE, values)
            cached = board.map_frame(p, SHA, SIZE, values, cache_bench_geometry=True)
            self.assertEqual(canonical(cached), canonical(ordinary))
            self.assertEqual(cached["calibration_status"], "withheld" if values else "accepted")

    def test_invalid_polygon_refused_in_both_modes(self):
        p = fixture()
        p["bench_slots"][0]["polygon_px"] = [[400,550],[460,610],[400,610],[460,550]]
        for enabled in (False, True):
            with self.assertRaisesRegex(ValueError, "strictly convex"):
                board.map_frame(p, SHA, SIZE, [], cache_bench_geometry=enabled)


if __name__ == "__main__":
    unittest.main()
