"""Generated experiments for the narrow visible-grid proposal, not gameplay."""
import unittest

import numpy as np
from PIL import Image,ImageDraw

from detect_visible_grid import detect, prior, POLYS
from board_coordinates import project

SHA="a"*64
DIMS=(720,405)
VIEW=[0,0,*DIMS]


def generated(*,stroke=False,context=True):
    im=Image.new("RGB",DIMS,(80,52,37))
    d=ImageDraw.Draw(im)
    if context:
        d.rectangle((113,340,587,405),fill=(14,22,23))
        d.text((330,367),"fixture",fill=(204,177,134))
    if stroke:
        xy=project(prior(),POLYS).reshape((-1,6,2))*DIMS
        for a in xy:
            vertices=[tuple(p) for p in a]
            d.line(vertices+[vertices[0]],fill=(14,111,139),width=3)
    return im


class Tests(unittest.TestCase):
    def test_candidate_geometry_never_occupancy(self):
        out=detect(generated(stroke=True),SHA,VIEW)
        self.assertEqual(out["status"],"visible_grid_candidate")
        self.assertEqual(len(out["geometry"]["cells"]),28)
        self.assertEqual(out["owner_alignment"],"unknown")
        self.assertTrue(all(x["occupancy"]=="unknown" for x in out["geometry"]["cells"]))
        self.assertIsNone(out["timestamp"])

    def test_dark_context_without_strokes_is_insufficient(self):
        out=detect(generated(),SHA,VIEW)
        self.assertEqual(out["status"],"withheld")
        self.assertIsNone(out["geometry"])

    def test_strokes_without_context_withheld(self):
        out=detect(generated(stroke=True,context=False),SHA,VIEW)
        self.assertEqual(out["status"],"withheld")
        self.assertEqual(out["reason"],"no_matching_broad_dark_lower_panel_context")

    def test_bad_source_and_view_rejected(self):
        with self.assertRaises(ValueError):
            detect(generated(),"*bad*",VIEW)
        with self.assertRaises(ValueError):
            detect(generated(),SHA,[-1,0,720,405])


if __name__=="__main__":
    unittest.main()
