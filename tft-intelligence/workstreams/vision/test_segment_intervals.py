import json
from pathlib import Path
import tempfile
import unittest

import vision


class SegmentIntervals(unittest.TestCase):
    def test_review_intervals_use_integer_microseconds(self):
        cases = [(0, 1, True), (False, 1, False), (0, True, False),
                 (0.5, 10, False), (0, 10.0, False),
                 (0, float('inf'), False), (0, float('nan'), False)]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'profile.json'
            for start, end, accepted in cases:
                with self.subTest(start=start, end=end):
                    segment = dict(start_us=start, end_us=end, viewport=[0, 0, 1, 1])
                    profile = dict(asset_sha256='a'*64, source_class='synthetic_fixture',
                                   frame_size=[4, 4], segments=[segment])
                    path.write_text(json.dumps(profile))
                    if accepted:
                        self.assertEqual(vision.read_profile(path, 'a'*64)['segments'], [segment])
                    else:
                        with self.assertRaisesRegex(ValueError, 'invalid segment'):
                            vision.read_profile(path, 'a'*64)
