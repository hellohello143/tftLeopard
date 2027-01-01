import unittest
from unittest.mock import Mock, patch
from fractions import Fraction
from PIL import Image
from ocr_cache import OcrCache
import vision


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.crop = Image.new('RGB', (10, 10))
        self.reader = Mock(return_value=('12', .9, None))

    def test_config_and_crop(self):
        c = OcrCache()
        f = {'lang': 'eng', 'pattern': '[0-9]+', 'min_score': .6, 'preprocess': 'hud'}
        c.read(self.crop, 'a', f, self.reader)
        c.read(self.crop, 'a', dict(reversed(list(f.items()))), self.reader)
        c.read(self.crop, 'b', f, self.reader)
        for k, v in [('lang', 'fra'), ('pattern', 'x'), ('min_score', .8), ('preprocess', 'native')]:
            c.read(self.crop, 'a', dict(f, **{k: v}), self.reader)
        self.assertEqual((c.hits, c.misses), (1, 6))

    def test_transient(self):
        c = OcrCache()
        r = Mock(side_effect=[(None, None, 'ocr_engine_unavailable'), ('0', .8, None)])
        self.assertIsNone(c.read(self.crop, 'a', {}, r)[0])
        self.assertEqual(c.read(self.crop, 'a', {}, r)[0], '0')
        self.assertEqual(c.read(self.crop, 'a', {}, r)[0], '0')
        self.assertEqual((c.hits, c.misses), (1, 2))

    def test_lru(self):
        c = OcrCache(2)
        for digest in ['a', 'b', 'a', 'c', 'a', 'b']:
            c.read(self.crop, digest, {}, self.reader)
        self.assertEqual((c.hits, c.misses), (2, 4))

    def test_decode_scope_and_masks(self):
        field = dict(field="gold", kind="ocr", rect=[0, 0, 1, 1])
        segment = dict(fields=[field], start_us=0, end_us=3000000,
                       view="own", segment_id="a", viewport=[0, 0, 1, 1])
        profile = dict(frame_size=[10, 10], segments=[segment], _cal_sha="a"*64)
        frames = [(i, Fraction(1), self.crop) for i in range(3)]
        with patch.object(vision, "sha", return_value="b"*64), \
             patch.object(vision, "read_profile", return_value=profile), \
             patch.object(vision, "samples", return_value=frames), \
             patch.object(vision, "ocr", self.reader):
            cached = list(vision.decode("video", "profile", 1))
            self.assertEqual(self.reader.call_count, 1)
            uncached = list(vision.decode("video", "profile", 1, cache_entries=0))
            self.assertEqual(self.reader.call_count, 4)
            self.assertEqual(cached, uncached)
            self.assertEqual([r["pts"] for r in cached], [0, 1, 2])
            segment["occlusions"] = [[.5, .5, .6, .6]]
            masked = list(vision.decode("video", "profile", 1))
            self.assertEqual(self.reader.call_count, 4)
            self.assertTrue(all(r["observations"][0]["reason"] == "declared_occlusion"
                                for r in masked))

    def test_disabled(self):
        c = OcrCache(0)
        for _ in range(2):
            c.read(self.crop, 'a', {}, self.reader)
        self.assertEqual((c.hits, c.misses), (0, 2))


if __name__ == '__main__':
    unittest.main()
