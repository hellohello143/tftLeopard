import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from hud_score import score, score_files


class HUDScoreTests(unittest.TestCase):
    def setUp(self):
        self.asset = 'a' * 64
        self.truth = dict(asset_sha256=self.asset, fields=['gold'], samples=[
            dict(pts=i, time_base='1/1000', labels={'gold': label})
            for i, label in enumerate(['0', '2', '3', None, {'unknown': True}])])
        self.rows = [dict(asset_sha256=self.asset, pts=i, time_base='1/1000',
                          observations=[] if v is None else [
                              dict(field='gold', status='machine_candidate', value=v)])
                     for i, v in enumerate(['0', '9', None, '4', '8'])]

    def test_counts(self):
        result = score(iter(self.rows), self.truth)
        c = result['per_field']['gold']
        self.assertEqual([c[k] for k in ('correct', 'wrong', 'withheld_readable',
                                        'hidden', 'hidden_false_accept', 'unreadable')],
                         [1, 1, 1, 1, 1, 1])
        self.assertEqual(result['totals']['accuracy'], 1/3)

    def test_no_readable(self):
        self.truth['samples'] = self.truth['samples'][3:]
        self.assertIsNone(score(self.rows[3:], self.truth)['totals']['accuracy'])

    def test_invalid(self):
        for rows in (self.rows[:-1], self.rows + self.rows[-1:], self.rows[::-1],
                     [dict(self.rows[0], asset_sha256='b'*64)] + self.rows[1:],
                     [dict(self.rows[0], time_base='1/0')] + self.rows[1:]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                score(rows, self.truth)

    def test_coverage_and_duplicates(self):
        self.truth['samples'][0]['labels'] = {}
        with self.assertRaises(ValueError):
            score(self.rows, self.truth)
        self.truth['samples'][0]['labels'] = {'gold': '0'}
        self.rows[0]['observations'] *= 2
        with self.assertRaises(ValueError):
            score(self.rows, self.truth)

    def test_no_contradictory_or_empty_evidence(self):
        self.rows[0]["observations"][0]["status"] = "unknown"
        with self.assertRaisesRegex(ValueError, "mismatch"):
            score(self.rows, self.truth)
        with self.assertRaises(ValueError):
            score([], dict(self.truth, samples=[]))

    def test_digests_and_no_raw_labels(self):
        with tempfile.TemporaryDirectory() as temp:
            truth = Path(temp) / "truth.json"
            obs = Path(temp) / "observations.jsonl"
            truth.write_text(json.dumps(self.truth))
            obs.write_text("".join(json.dumps(row) + "\n" for row in self.rows))
            result = score_files(obs, truth)
            self.assertEqual(result["truth_sha256"], hashlib.sha256(truth.read_bytes()).hexdigest())
            self.assertEqual(result["observations_sha256"], hashlib.sha256(obs.read_bytes()).hexdigest())
            self.assertNotIn("labels", json.dumps(result))
            self.assertEqual(result["totals"]["correct"], 1)

    def test_unknown_status_withheld(self):
        self.rows[0]['observations'][0].update(status='unknown', value=None)
        self.assertEqual(score(self.rows, self.truth)['totals']['withheld_readable'], 2)


if __name__ == '__main__':
    unittest.main()
