from unittest import TestCase,main
from unittest.mock import patch
from PIL import Image
from routing import evidence
class TestRouting(TestCase):
    def check(self, points,yes):
        with patch("routing.locate",return_value=[{"point_xy_px":p} for p in points]):
            out=evidence(Image.new("RGB",(1280,720)));self.assertEqual(yes,out["candidate_phase"]!="unknown");self.assertFalse(out["state_write"]);self.assertIsNone(out["verified_phase"])
    def test_no_points(self):self.check([],False)
    def test_sparse(self):self.check([(200,100),(400,250),(600,200)],False)
    def test_horizontal_hud(self):self.check([(200,200),(400,201),(500,198),(700,204)],False)
    def test_vertical_hud(self):self.check([(200,100),(220,200),(225,400),(240,250)],False)
    def test_multiple_2d(self):self.check([(200,100),(400,110),(220,350),(420,355)],True)
if __name__=="__main__":main()
