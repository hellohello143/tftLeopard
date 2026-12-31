import unittest
import numpy as np
from PIL import Image
from icon_search import search_icon


class IconSearchTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(92)
        self.icon = Image.fromarray(rng.integers(0, 256, (9, 11, 3), dtype=np.uint8))
        self.other = Image.fromarray(rng.integers(0, 256, (9, 11, 3), dtype=np.uint8))
        self.frame = Image.new("RGB", (70, 60), (20, 20, 20))
        self.box = [25, 23, 36, 32]

    def match(self, templates=None, **kwargs):
        return search_icon(self.frame, self.box,
                           templates if templates is not None else [("a", self.icon), ("b", self.other)],
                           kwargs.get("radius", 5), kwargs.get("min_score", .9), kwargs.get("min_margin", .03))

    def test_shift(self):
        self.frame.paste(self.icon, (28, 20))
        self.assertEqual(self.match(), ([28, 20, 39, 29], "a", 1.0, None))

    def test_zero(self):
        self.frame.paste(self.icon, (25, 23))
        self.assertEqual(self.match(), (self.box, "a", 1.0, None))

    def test_distractor(self):
        self.frame.paste(self.icon, (22, 22))
        self.assertEqual(self.match([("b", self.other), ("a", self.icon)])[1], "a")

    def test_distinct_id_tie(self):
        self.frame.paste(self.icon, (25, 23))
        result = self.match([("a", self.icon), ("b", self.icon)], min_margin=0)
        self.assertEqual(result, (self.box, None, 1.0, "ambiguous_templates"))

    def test_negative(self):
        self.assertEqual(self.match()[3], "low_template_similarity")
        self.assertEqual(self.match([])[3], "low_template_similarity")

    def test_spatial_tie(self):
        self.frame.paste(self.icon, (20, 23))
        self.frame.paste(self.icon, (31, 23))
        self.assertEqual(self.match(radius=6)[3], "ambiguous_templates")

    def test_bounds(self):
        for box in ([0, 0, 11, 9], [65, 50, 71, 59], [20, 20, 20, 30]):
            with self.assertRaises(ValueError):
                search_icon(self.frame, box, [], 2, .9, .03)
        for radius in (0, 13, 1.5):
            with self.assertRaises(ValueError):
                self.match(radius=radius)

    def test_flat_frame(self):
        solid = Image.new("RGB", (11, 9), (20, 20, 20))
        self.assertEqual(self.match([("solid", solid)])[3], "ambiguous_templates")

    def test_block_bounds_match_exhaustive_scoring(self):
        # Odd sizes and near misses exercise partial edge blocks and runner-up pruning.
        rng = np.random.default_rng(144)
        for h, w in [(3, 4), (13, 15), (34, 27)]:
            pixels = rng.integers(0, 256, (h+6, w+6, 3), dtype=np.uint8)
            frame = Image.fromarray(pixels)
            box = [3, 3, w+3, h+3]
            for delta in [1, 12, 36, 90]:
                patch = pixels[5:5+h, 1:1+w].astype(np.int16)
                refs = [np.clip(patch + d, 0, 255).astype(np.uint8) for d in (delta, -delta, 120)]
                templates = [(str(i), Image.fromarray(ref)) for i, ref in enumerate(refs)]
                scores = []
                for name, ref in enumerate(refs):
                    error, y, x = min(
                        (np.abs(pixels[j:j+h, i:i+w].astype(np.int16)-ref).sum(), j, i)
                        for i in range(7) for j in range(7))
                    scores.append((1.-error/(255*h*w*3), str(name), [x,y,x+w,y+h]))
                scores.sort(reverse=True)
                score, name, match = scores[0]
                reason = ("low_template_similarity" if score < .75 else
                          "ambiguous_templates" if score-scores[1][0] < .003 else None)
                actual = search_icon(frame, box, templates, 3, .75, .003)
                self.assertEqual(actual, (box if reason else match, None if reason else name, score, reason))

    def test_duplicate_ids(self):
        with self.assertRaises(ValueError):
            self.match([("a", self.icon), ("a", self.other)])


if __name__ == "__main__":
    unittest.main()
