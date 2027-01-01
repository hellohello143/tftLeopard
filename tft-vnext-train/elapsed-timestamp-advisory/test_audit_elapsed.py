import hashlib
import json
import unittest
from fractions import Fraction
from audit_elapsed import audit

class ElapsedAuditTests(unittest.TestCase):
    def fixture(self, pts=(1, 2, 3), base="1/30", segments=None):
        if segments is None:
            segments = [{"start_us": 0, "end_us": 33334}, {"start_us": 33334, "end_us": 67000}]
        asset = "a" * 64
        profile = json.dumps(dict(asset_sha256=asset, source_class="synthetic_fixture", segments=segments)).encode()
        digest = hashlib.sha256(profile).hexdigest()
        times = [round(p * Fraction(base) * 1000000) for p in pts]
        rows = [dict(schema_version="tft-vision/0.3.1", asset_sha256=asset,
                     calibration_sha256=digest, sample_index=i, pts=p, time_base=base,
                     source_class="synthetic_fixture", source_time_us=t,
                     elapsed_us=t-times[0]) for i, (p,t) in enumerate(zip(pts,times))]
        return rows, profile

    def run_audit(self, rows, profile):
        return audit(map(json.dumps, rows), profile)

    def test_fractional_origin_boundary(self):
        r = self.run_audit(*self.fixture())
        self.assertEqual((r["samples"], r["elapsed_disagreements"], r["profile_interval_disagreements"], r["max_abs_elapsed_delta_us"]), (3,1,1,1))

    def test_integral_origin(self):
        r = self.run_audit(*self.fixture(pts=(0,1,2)))
        self.assertEqual((r["elapsed_disagreements"], r["profile_interval_disagreements"]), (0,0))

    def test_gap_and_negative_origin(self):
        r = self.run_audit(*self.fixture(pts=(-2,-1,0), segments=[{"start_us":0,"end_us":33334}]))
        self.assertEqual((r["elapsed_disagreements"], r["profile_interval_disagreements"]), (1,1))

    def test_same_interval(self):
        r = self.run_audit(*self.fixture(segments=[{"start_us":0,"end_us":100000}]))
        self.assertEqual((r["elapsed_disagreements"], r["profile_interval_disagreements"]), (1,0))

    def test_reject_excerpt_or_tampering(self):
        rows, profile = self.fixture()
        with self.assertRaises(ValueError):
            self.run_audit(rows[1:], profile)
        with self.assertRaises(ValueError):
            self.run_audit(rows, profile + b" ")
        rows[1]["elapsed_us"] -= 1
        with self.assertRaises(ValueError):
            self.run_audit(rows, profile)

    def test_reject_overlap(self):
        with self.assertRaises(ValueError):
            self.run_audit(*self.fixture(segments=[{"start_us":0,"end_us":10},{"start_us":9,"end_us":20}]))

if __name__ == "__main__":
    unittest.main()
