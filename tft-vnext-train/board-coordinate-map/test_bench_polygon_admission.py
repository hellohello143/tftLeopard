import math, unittest
from test_board_coordinates import fixture, obs, call
class BenchPolygonAdmission(unittest.TestCase):
    def test_self_intersecting_star_does_not_supply_occupancy(self):
        p=fixture()
        p["bench_slots"][0]["polygon_px"]=[
            [465+25*math.cos(i*4*math.pi/5),590+25*math.sin(i*4*math.pi/5)]
            for i in range(5)]
        with self.assertRaisesRegex(ValueError,"simple strictly convex"):
            call(p,obs([465,590],region_hint="near_bench"))
    def test_convex_winding_preserves_mapping(self):
        p=fixture()
        o=obs([465,590],region_hint="near_bench")
        for _ in range(2):
            self.assertEqual(call(p,o)["positions"][0]["bench_owner_slot"],2)
            p["bench_slots"][0]["polygon_px"].reverse()
