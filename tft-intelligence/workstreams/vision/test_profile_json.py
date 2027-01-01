import json
import tempfile
import unittest
from pathlib import Path
import vision

class ProfileJSON(unittest.TestCase):
    def test_duplicate_and_nonfinite_profile_values(self):
        digest='a'*64
        profile=dict(asset_sha256=digest,source_class='synthetic_fixture',frame_size=[8,8],
                     segments=[dict(start_us=0,end_us=1,viewport=[0,0,1,1],fields=[dict(field='x',kind='region',rect=[0,0,1,1])])])
        raw=json.dumps(profile)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'profile.json'
            p.write_text(raw)
            self.assertEqual(vision.read_profile(p,digest)['segments'], profile['segments'])
            cases=[
                raw.replace('"asset_sha256":', '"asset_sha256": "other", "asset_sha256":'),
                raw.replace('"start_us": 0', '"start_us": true, "start_us": 0'),
                raw.replace('"kind": "region"', '"kind": "ocr", "kind": "region"'),
                raw.replace('"kind": "region"', '"\\u006bind": "ocr", "kind": "region"'),
                raw[:-1]+', "extra": NaN}',
                raw[:-1]+', "extra": Infinity}',
                raw[:-1]+', "extra": -Infinity}',
                raw[:-1]+', "extra": 1e999}']
            for bad in cases:
                with self.subTest(bad=bad):
                    p.write_text(bad)
                    with self.assertRaisesRegex(ValueError,'Duplicate calibration|Nonfinite calibration'):
                        vision.read_profile(p,digest)
