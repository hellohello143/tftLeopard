"""Generated CLI regressions for sparse tracklet scope and temporal admission."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tracklets import track


def row(t, **changes):
    r = {"elapsed_us": t, "asset_sha256": "a"*64,
         "calibration_sha256": "b"*64, "segment_id": "generated",
         "view": "player", "source_class": "authorized_gameplay",
         "scene_cut_candidate": False, "pts": t, "time_base": "1/1000000",
         "observations": [{"field": "generated.gold", "status": "machine_candidate",
                           "value": "20", "bbox_xyxy_px": [10, 10, 20, 20],
                           "roi_rgb_sha256": "e"*64}]}
    r.update(changes)
    return r


class ScopeTests(unittest.TestCase):
    def cli(self, rows):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            inp, out = p/"input.jsonl", p/"chains.jsonl"
            inp.write_text("".join(json.dumps(r)+"\n" for r in rows), encoding="utf8")
            proc = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("tracklets.py")),
                                   str(inp), "--out", str(out)], capture_output=True, text=True)
            return proc, ([json.loads(l) for l in out.read_text().splitlines()] if out.exists() else None)

    def test_context_changes_close_chain(self):
        for change in ({"calibration_sha256": "c"*64},
                       {"source_class": "synthetic_fixture"},
                       {"calibration_sha256": None}):
            with self.subTest(change=change):
                rows = [row(0), row(1000, **change)]
                proc, chains = self.cli(rows)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(chains, track(rows))
                self.assertEqual([c["sample_count"] for c in chains], [1, 1])
                self.assertEqual(chains[0]["end_reason"], "source_or_calibration_change")
                self.assertEqual(chains[1]["source_class"], rows[1]["source_class"])
                self.assertEqual(len({c["id"] for c in chains}), 2)

    def test_legacy_unknown_calibration(self):
        a, b = row(0), row(1000, calibration_sha256=None)
        a.pop("calibration_sha256")
        self.assertEqual([c["sample_count"] for c in track([a,b])], [2])
        b = row(1000)
        self.assertEqual([c["sample_count"] for c in track([a,b])], [1, 1])
        a, b = row(0), row(1000)
        self.assertEqual([c["sample_count"] for c in track([a,b])], [2])

    def test_interleaved_assets_keep_per_asset_order(self):
        b = row(0, asset_sha256="d"*64)
        proc, chains = self.cli([row(0), b, row(1000)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(chains), 3)
        self.assertEqual(len({c["id"] for c in chains}), 3)
        # Same key/time after intervening asset used to create a duplicate ID.
        for bad in (row(0), row(-1), row(0, calibration_sha256="c"*64)):
            with self.subTest(bad=bad):
                proc, chains = self.cli([row(0), b, bad])
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("out of temporal order", proc.stderr)
                self.assertIsNone(chains)

    def test_existing_boundary_reasons(self):
        for changes, reason in (({"view": "broadcast"}, "segment_or_view_change"),
                                ({"scene_cut_candidate": True}, "visual_cut_candidate")):
            self.assertEqual(track([row(0), row(1000, **changes)])[0]["end_reason"], reason)
        self.assertEqual(track([row(0), row(1500001)])[0]["end_reason"], "observation_gap")


if __name__ == "__main__":
    unittest.main()
