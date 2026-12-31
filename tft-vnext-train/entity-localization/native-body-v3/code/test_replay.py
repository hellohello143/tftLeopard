"""Synthetic scorer regression tests. No private data required."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import replay


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pred = {'rows': []}
        self.truth = {'rows': []}
        for h in ('a' * 64, 'b' * 64):
            self.pred['rows'].append(dict(
                source_sha256=h, cohort='review', source_dimensions=[100, 100],
                status='diagnostic_candidate_only', timing_ms=[1.0],
                candidates=[dict(source_body_xyxy=[10, 10, 30, 30])]))
            self.truth['rows'].append(dict(
                source_sha256=h, cohort='review', source_dimensions=[100, 100],
                boxes=[[10, 10, 30, 30]]))

    def run_score(self):
        for name, doc in [('pred', self.pred), ('truth', self.truth)]:
            (self.root / name).write_text(json.dumps(doc))
        replay.score(self.root / 'pred', self.root / 'truth',
                     self.root / 'out', self.root / 'aggregate')
        return json.loads((self.root / 'aggregate').read_text())['table']['all']

    def test_order_independent_and_complete(self):
        self.truth['rows'].reverse()
        self.assertEqual(self.run_score()['label_relative_f1'], 1.0)

    def test_duplicate_prediction_cannot_replace_missing_source(self):
        self.pred['rows'][1] = copy.deepcopy(self.pred['rows'][0])
        with self.assertRaisesRegex(ValueError, 'duplicate prediction'):
            self.run_score()

    def test_duplicate_truth_rejected(self):
        self.truth['rows'][1] = copy.deepcopy(self.truth['rows'][0])
        with self.assertRaisesRegex(ValueError, 'duplicate truth'):
            self.run_score()

    def test_different_hash_set(self):
        self.pred['rows'][1]['source_sha256'] = 'c' * 64
        with self.assertRaisesRegex(ValueError, 'hashes differ'):
            self.run_score()

    def test_cohort_and_dimensions(self):
        self.pred['rows'][0]['cohort'] = 'other'
        with self.assertRaisesRegex(ValueError, 'cohort mismatch'):
            self.run_score()
        self.pred['rows'][0]['cohort'] = 'review'
        self.truth['rows'][0]['source_dimensions'] = [90, 100]
        with self.assertRaisesRegex(ValueError, 'dimension mismatch'):
            self.run_score()

    def test_invalid_geometry_and_timings(self):
        for bad in ([0, 0, 0, 2], [0, 0, 101, 2], [0, 0, float('nan'), 2], [True, 0, 2, 2]):
            self.pred['rows'][0]['candidates'][0]['source_body_xyxy'] = bad
            with self.assertRaises(ValueError):
                self.run_score()
        self.pred['rows'][0]['candidates'][0]['source_body_xyxy'] = [1, 1, 2, 2]
        self.pred['rows'][0]['timing_ms'] = [-1]
        with self.assertRaises(ValueError):
            self.run_score()

    def test_unsupported_and_one_to_one_box_matching(self):
        self.pred['rows'][0].update(status='unsupported_size', candidates=[], timing_ms=[])
        self.pred['rows'][1]['candidates'] *= 2
        result = self.run_score()
        self.assertEqual((result['match'], result['miss'], result['unmatched'], result['unsupported']),
                         (1, 1, 1, 1))

    def test_freeze_mismatch_rejected(self):
        freeze = {'checksums': {str(self.root / 'artifact'): '0' * 64}}
        (self.root / 'artifact').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'freeze checksum mismatch'):
            replay.check_freeze(freeze)

    def test_prediction_rejects_nondeterminism(self):
        from PIL import Image

        image = self.root / 'image.png'
        Image.new('RGB', (1280, 720)).save(image)
        inputs = self.root / 'inputs'
        inputs.write_text(json.dumps({'rows': [dict(
            source_file=image.name, source_sha256=replay.sha(image),
            source_dimensions=[1280, 720], cohort='review')]}))
        freeze = self.root / 'freeze'
        freeze.write_text(json.dumps({'checksums': {}}))
        with mock.patch.object(replay, 'SOURCE', self.root), \
             mock.patch.object(replay.joblib, 'load'), \
             mock.patch.object(replay, 'predict_array', side_effect=[[], [{}]]):
            with self.assertRaisesRegex(ValueError, 'non-deterministic'):
                replay.predict(inputs, freeze, self.root / 'output', 1)
        self.assertFalse((self.root / 'output').exists())

    def test_prediction_rejects_unsupported_claims(self):
        from PIL import Image

        image = self.root / 'image.png'
        Image.new('RGB', (1280, 720)).save(image)
        inputs = self.root / 'inputs'
        inputs.write_text(json.dumps({'rows': [dict(
            source_file=image.name, source_sha256=replay.sha(image),
            source_dimensions=[1280, 720], cohort='review')]}))
        freeze = self.root / 'freeze'
        freeze.write_text(json.dumps({'checksums': {}}))
        candidate = dict(identity='unit', occupancy='unknown', evidence_status='unreviewed_candidate')
        with mock.patch.object(replay, 'SOURCE', self.root), \
             mock.patch.object(replay.joblib, 'load'), \
             mock.patch.object(replay, 'predict_array', return_value=[candidate]):
            with self.assertRaisesRegex(ValueError, 'unsupported claims'):
                replay.predict(inputs, freeze, self.root / 'output', 1)

    def test_optimized_python_rejects_duplicates(self):
        self.pred['rows'][1] = copy.deepcopy(self.pred['rows'][0])
        for name, doc in [('pred', self.pred), ('truth', self.truth)]:
            (self.root / name).write_text(json.dumps(doc))
        proc = subprocess.run([sys.executable, '-O', str(Path(replay.__file__)), 'score',
                               '--pred', str(self.root / 'pred'), '--truth', str(self.root / 'truth'),
                               '--out', str(self.root / 'out'), '--aggregate', str(self.root / 'aggregate')],
                              capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('duplicate prediction', proc.stderr)
        self.assertFalse((self.root / 'aggregate').exists())


if __name__ == '__main__':
    unittest.main()
