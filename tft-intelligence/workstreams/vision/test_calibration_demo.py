"""End-to-end checks for the generated calibration demonstration."""
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from calibration_demo import EXPECTED_BOX, run_demo
from vision import sha, VERSION


class CalibrationDemoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.summary = run_demo(cls.root)

    def test_shifted_search_and_withholding(self):
        s = self.summary
        self.assertEqual(s["samples"], 7)
        self.assertEqual(s["fixed_crop"]["exact_localizations"], 0)
        self.assertEqual(s["fixed_crop"]["withheld"], 5)
        self.assertEqual(s["bounded_search"]["exact_localizations"], 5)
        self.assertTrue(s["bounded_search"]["correct_ids_in_order"])
        self.assertEqual(s["search_evidence"]["bbox_xyxy_px"], EXPECTED_BOX)
        self.assertIn("declared_occlusion", s["withheld_counters"])
        self.assertEqual(s["board"]["distinct_cells"], 28)
        self.assertEqual(s["board"]["observations"], 140)
        self.assertEqual(s["board"]["unknown"], s["board"]["observations"])

    def test_persisted_evidence_and_hashes(self):
        folder = self.root / "fixture"
        mapping = json.loads((folder / "mapping.json").read_text())
        self.assertEqual(mapping["source_sha256"], sha(folder / "fixture.mkv"))
        self.assertEqual(mapping["calibration_sha256"], sha(folder / "calibration.json"))
        release = json.loads((self.root / "results/release.json").read_text())
        self.assertEqual(release["runs"][0]["version"], VERSION)
        facts = {f["id"]: f for f in release["facts"]}
        evidence = {e["id"]: e for e in release["evidence"]}
        links = release["fact_evidence"]
        shape = next(link for link in links
                     if facts[link["fact_id"]]["field"].endswith("fixture.shape_id")
                     and facts[link["fact_id"]]["status"] == "known")
        pointer = json.loads(evidence[shape["evidence_id"]]["pointer"])
        self.assertEqual(pointer["bbox_xyxy_px"], EXPECTED_BOX)
        self.assertEqual(pointer["calibration_sha256"], mapping["calibration_sha256"])
        for k in ("roi_rgb_sha256", "search_rgb_sha256"):
            self.assertEqual(len(bytes.fromhex(pointer[k])), 32)
        rows = [json.loads(line) for line in
                (self.root / "results/observations.jsonl").read_text().splitlines()]
        hidden = [o for row in rows for o in row["observations"]
                  if o["field"] == "fixture.counter_text" and o["reason"] == "declared_occlusion"]
        self.assertEqual(len(hidden), 1)
        self.assertIsNone(hidden[0]["value"])
        matching = [o for row in rows for o in row["observations"]
                    if o["field"] == "fixture.shape_id"
                    and o["roi_rgb_sha256"] == pointer["roi_rgb_sha256"]]
        self.assertTrue(any(o.get("search_rgb_sha256") == pointer["search_rgb_sha256"]
                            for o in matching))
        for ident, digest in self.summary["search_evidence"]["reference_assets_sha256"].items():
            self.assertEqual(sha(folder / (ident + ".png")), digest)
        with sqlite3.connect(self.root / "results/release.sqlite") as db:
            self.assertEqual(db.execute("select count(*) from evidence").fetchone()[0], len(evidence))
            saved = db.execute("select pointer from evidence where id=?",
                               (shape["evidence_id"],)).fetchone()
            self.assertEqual(json.loads(saved[0]), pointer)
        board = [f for f in facts.values() if f["field"].startswith("perception.candidate.board.")]
        self.assertEqual(len({f["field"] for f in board}), 28)
        self.assertTrue(all(f["status"] == "unknown" and f["value"] is None for f in board))


if __name__ == "__main__":
    unittest.main()
