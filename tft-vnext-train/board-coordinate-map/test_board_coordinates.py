"""Generated regression fixtures; no gameplay media or source labels."""
import copy
import unittest

import numpy as np
from board_coordinates import grid_point, map_frame, observations_from_detector_hints, project


SHA = "a" * 64
SIZE = [1280, 720]
VIEW = [0, 0, *SIZE]
H = np.array([[78., 21., 302.], [1., -28., 538.], [.0008, .049, 1.]])
FITS = [(0, 0), (0, 3), (0, 6), (1, 1), (2, 5)]
CHECKS = [(0, 2), (1, 0), (2, 3), (3, 2), (3, 6)]


def pixel(row, col, parity=0):
    return project(H, [grid_point(row, col, parity)])[0].tolist()


def fixture(rows=4, parity=0):
    anchors = []
    fit = FITS + [(rows-1, 0), (rows-1, 5)]
    check = CHECKS + ([(6, 1), (7, 6)] if rows == 8 else [])
    for role, cells in (("fit",fit),("check",check)):
        for r,c in cells:
            anchors.append(dict(role=role, row=r, col=c, px=pixel(r,c,parity),
                                evidence="reviewed_hex_center"))
    return dict(scope="synthetic", source_sha256=SHA,frame_size=SIZE,
                viewport_xyxy_px=VIEW, view="own", phase="planning",
                owner_alignment="near_same_as_screen", orientation_reviewed=True,
                board=dict(rows=rows,shifted_parity=parity,anchors=anchors),
                bench_slots=[
                  dict(region="near_bench", screen_slot=2, evidence="reviewed_bench_polygon",
                       polygon_px=[[439,575],[494,575],[499,610],[432,610]]),
                  dict(region="far_bench", screen_slot=1, evidence="reviewed_bench_polygon",
                       polygon_px=[[254,185],[298,185],[295,212],[253,212]])])


def obs(point, **override):
    o=dict(observation_id="unit-1",point_xy_px=point,uncertainty_px=2.0,
           anchor_kind="reviewed_contact",region_hint="unknown",contact_visible="yes",
           actor_kind="unit",actor_is_viewed_owner_unit=True,motion_state="stationary")
    o.update(override)
    return o


def call(p,o=None):
    return map_frame(p,SHA,SIZE,[] if o is None else (o if isinstance(o,list) else [o]))


class Tests(unittest.TestCase):
    def test_projective_28_hexes_and_explicit_rc(self):
        d=call(fixture(),obs(pixel(3,4)))
        self.assertEqual(d["calibration_status"],"accepted")
        self.assertEqual(len(d["calibration"]["cells"]),28)
        self.assertLess(d["calibration"]["withheld_rmse_px"],1e-8)
        self.assertEqual(d["positions"][0]["deployment_rc"],[3,4])
        self.assertEqual(d["calibration"]["cells"][20]["occupancy_without_observation"],"unknown")
        self.assertIsNone(d["frame_timestamp"])

    def test_wrong_raster_or_stale_candidate_refused(self):
        with self.assertRaisesRegex(ValueError,"match source"):
            map_frame(fixture(),"b"*64,SIZE,[])
        with self.assertRaisesRegex(ValueError,"match source"):
            map_frame(fixture(),SHA,[1279,720],[])
        with self.assertRaisesRegex(ValueError,"another source"):
            call(fixture(),obs(pixel(1,2),source_sha256="b"*64))

    def test_bad_holdback_withholds_board(self):
        p=fixture()
        a=next(a for a in p["board"]["anchors"] if a["role"]=="check")
        a["px"][0]+=20
        d=call(p,obs(pixel(0,2)))
        self.assertEqual(d["calibration_status"],"withheld")
        self.assertIsNone(d["positions"][0]["cell"])

    def test_duplicate_anchor_refused(self):
        p=fixture()
        p["board"]["anchors"].append(copy.deepcopy(p["board"]["anchors"][0]))
        self.assertEqual(call(p)["calibration_status"],"withheld")

    def test_unreviewed_orientation_refused(self):
        p=fixture()
        p["orientation_reviewed"]=False
        with self.assertRaisesRegex(ValueError,"orientation"):
            call(p)

    def test_unknown_scout_owner_retains_screen_local_cell_only(self):
        p=fixture()
        p.update(view="scouted",owner_alignment="unknown")
        x=call(p,obs(pixel(1,3)))["positions"][0]
        self.assertEqual(x["cell"]["screen_col"],3)
        self.assertIsNone(x["deployment_rc"])

    def test_combat_only_projects_position(self):
        p=fixture()
        p.update(phase="combat")
        x=call(p,obs(pixel(2,1),motion_state="moving"))["positions"][0]
        self.assertEqual(x["cell"]["screen_row"],2)
        self.assertIsNotNone(x["board_plane_xy"])
        self.assertIsNone(x["deployment_rc"])

    def test_drag_rejected(self):
        x=call(fixture(),obs(pixel(2,1),motion_state="dragged"))["positions"][0]
        self.assertIsNone(x["cell"])
        self.assertIsNone(x["deployment_rc"])

    def test_floor_boundary_and_error_disk_abstain(self):
        p=fixture()
        midpoint=project(H,[[3.0,0.]])[0].tolist()
        x=call(p,obs(midpoint))["positions"][0]
        self.assertIsNone(x["cell"])
        self.assertEqual(len(x["candidates"]),2)

    def test_bbox_heuristic_never_promotes(self):
        x,y=pixel(1,1)
        o=obs(None,bbox_xyxy_px=[x-12,y-29,x+12,y+1],
              anchor_kind="bbox_heuristic_unverified")
        row=call(fixture(),o)["positions"][0]
        self.assertEqual(row["status"],"candidate_only")
        self.assertIsNone(row["cell"])
        self.assertIsNone(row["deployment_rc"])


    def test_detector_join_screens_clipping_and_never_promotes(self):
        x,y=pixel(1,1)
        hints=dict(coordinates="source_pixel_xyxy_half_open",source_sha256=SHA,frame_size=SIZE,
                   candidates=[dict(candidate_id="body-0",bbox_xyxy_px=[x-10,y-22,x+10,y+1],
                                    point_xy_px=[x,y],uncertainty_px=4.,anchor_kind="bbox_bottom_center",
                                    foot_contact_observed=False,edge_clipped=False)])
        all_rows=observations_from_detector_hints(hints,SHA,SIZE)
        row=call(fixture(),all_rows)["positions"][0]
        self.assertEqual(row["status"],"candidate_only")
        self.assertIsNone(row["deployment_rc"])
        hints["candidates"][0]["edge_clipped"]=True
        self.assertEqual(call(fixture(),observations_from_detector_hints(hints,SHA,SIZE))
                         ["positions"][0]["reason"],"contact_unavailable")
        hints["candidates"][0]["foot_contact_observed"]=True
        with self.assertRaisesRegex(ValueError,"reviewed contacts"):
            observations_from_detector_hints(hints,SHA,SIZE)

    def test_bench_is_separate_geometry(self):
        p=fixture()
        p["board"]=None
        x=call(p,obs([465,592],region_hint="near_bench"))["positions"][0]
        self.assertEqual(x["cell"]["region"],"near_bench")
        self.assertEqual(x["bench_owner_slot"],2)
        self.assertIsNone(x["deployment_rc"])

    def test_clip_and_unavailable_ground_do_not_map(self):
        x=call(fixture(),obs(pixel(0,0),contact_visible="no"))["positions"][0]
        self.assertIsNone(x["cell"])
        p=fixture()
        p["viewport_xyxy_px"]=[200,120,1200,680]
        o=obs([150,535])
        self.assertIsNone(call(p,o)["positions"][0]["cell"])

    def test_static_overlap_invalidates_deployment(self):
        p=fixture()
        a=obs(pixel(2,1))
        b=obs(pixel(2,1),observation_id="unit-2")
        result=call(p,[a,b])["positions"]
        self.assertTrue(all(x["reason"]=="conflicting_static_occupancy" and
                            x["deployment_rc"] is None for x in result))

    def test_far_eight_row_orientation_explicit_flip(self):
        p=fixture(rows=8,parity=1)
        p.update(view="scouted", owner_alignment="far_rotated_180")
        x=call(p,obs(pixel(6,4,parity=1)))["positions"][0]
        self.assertEqual(x["cell"]["screen_row"],6)
        self.assertEqual(x["deployment_rc"],[1,2])
        x=call(p,obs([275,200],region_hint="far_bench"))["positions"][0]
        self.assertEqual(x["bench_owner_slot"],7)

    def test_invalid_bbox_and_forged_contact_heuristic_rejected(self):
        with self.assertRaisesRegex(ValueError,"bbox"):
            call(fixture(),obs(pixel(1,1),bbox_xyxy_px=[0,0,1300,41]))
        x,y=pixel(1,1)
        with self.assertRaisesRegex(ValueError,"convention"):
            call(fixture(),obs([x+8,y],anchor_kind="bbox_bottom_center",
                                bbox_xyxy_px=[x-12,y-29,x+12,y+1]))


if __name__ == "__main__":
    unittest.main()
