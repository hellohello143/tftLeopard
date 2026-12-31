import unittest

import numpy as np

from board_grid import board_fields
from vision import board_point


RECT = [[.1, .2], [.9, .2], [.9, .8], [.1, .8]]
WARP = [[.25, .12], [.77, .19], [.94, .88], [.06, .82]]


def center_from_rect(rect):
    return [(rect[0]+rect[2])/2, (rect[1]+rect[3])/2]


class BoardGridTests(unittest.TestCase):
    def test_defaults_and_names(self):
        fields = board_fields(dict(prefix="board", corners=RECT))
        self.assertEqual(len(fields), 28)
        self.assertEqual(fields[0]["field"], "board.r0.c0")
        self.assertEqual(fields[-1]["field"], "board.r3.c6")
        self.assertTrue(all(f["kind"] == "region" for f in fields))
        for f in fields:
            x, y, X, Y = f["rect"]
            self.assertTrue(0 <= x < X <= 1 and 0 <= y < Y <= 1)
            self.assertEqual(set(f), {"field", "kind", "rect"})

    def test_affine_centers_and_dimensions_match_board_point(self):
        for rows, cols, stagger in [(4, 7, .5), (3, 5, 0), (2, 2, 1), (1, 1, .5)]:
            fields = board_fields(dict(prefix="b", corners=RECT, rows=rows, cols=cols,
                                       stagger=stagger, cell_size=[.6, .8]))
            for i, field in enumerate(fields):
                row, col = divmod(i, cols)
                expected = board_point(RECT, row, col, rows, cols, stagger)
                np.testing.assert_allclose(center_from_rect(field["rect"]), expected, atol=1e-12)
                x, y, X, Y = field["rect"]
                self.assertAlmostEqual(X-x, .8*.6/(cols+stagger))
                self.assertAlmostEqual(Y-y, .6*.8/rows)

    def test_projected_bounds_match_independent_point_samples(self):
        # board_point accepts fractional coordinates, so use it to sample each
        # inner rectangle by choosing row/col coordinates in the same board space.
        rows, cols, stagger = 4, 7, .5
        fields = board_fields(dict(prefix="b", corners=WARP))
        for i, field in enumerate(fields):
            row, col = divmod(i, cols)
            # A grid of unit coordinates can be represented by board_point
            # with stagger zero and fractional row and column indices.
            cx = (col+.5+(row%2)*stagger)/(cols+stagger)
            cy = (row+.5)/rows
            dx, dy = .7/(2*(cols+stagger)), .7/(2*rows)
            points = []
            for x, y in [(cx-dx, cy-dy), (cx+dx, cy-dy),
                         (cx+dx, cy+dy), (cx-dx, cy+dy)]:
                points.append(board_point(WARP, y*100-.5, x*100-.5, 100, 100, 0))
            points = np.array(points)
            expected = [*points.min(axis=0), *points.max(axis=0)]
            np.testing.assert_allclose(field["rect"], expected, atol=1e-12)

    def test_template_configuration_copied(self):
        extractor = {"kind": "template", "templates": {"empty": "empty.png"}, "min_score": .9}
        fields = board_fields(dict(prefix="b", corners=RECT, rows=1, cols=2, extractor=extractor))
        self.assertEqual(fields[1]["templates"], extractor["templates"])
        self.assertEqual(fields[1]["kind"], "template")
        self.assertNotIn("field", extractor)
        self.assertNotIn("rect", extractor)

    def test_invalid_corners(self):
        for corners in [None, [], [[0, 0]]*4,
                        [[0, 0], [1, 1], [1, 0], [0, 1]],  # crossed
                        [[0, 0], [1, 0], [.2, .2], [0, 1]],  # concave
                        [[0, 0], [0, 1], [1, 1], [1, 0]],  # reversed
                        [[0, 0], [1, 0], [1, 1e-13], [0, 1e-13]],
                        [[0, 0], [1, 0], [1, float("nan")], [0, 1]],
                        [[0, 0], [1.1, 0], [1, 1], [0, 1]]]:
            with self.subTest(corners=corners), self.assertRaises(ValueError):
                board_fields(dict(prefix="b", corners=corners))

    def test_invalid_specs(self):
        for changes in [dict(rows=0), dict(rows=True), dict(cols=1.2), dict(rows=33),
                        dict(rows=20, cols=20), dict(stagger=-.1), dict(stagger=float("inf")),
                        dict(stagger=1.1), dict(cell_size=[0, .7]), dict(cell_size=[1.1, .7]),
                        dict(cell_size=[.5]), dict(prefix=""), dict(prefix="../b"),
                        dict(extractor={}), dict(extractor={"kind": "ocr"}),
                        dict(extractor={"templates": {"x": "x.png"}, "rect": []})]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                board_fields(dict({"prefix": "b", "corners": RECT}, **changes))


if __name__ == "__main__":
    unittest.main()
