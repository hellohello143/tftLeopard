"""Generated registration regressions, without game pixels or review inputs."""
import unittest

import numpy as np
from PIL import Image, ImageFilter

from arena_registration import load_reference,register
from board_coordinates import grid_point,map_frame,project
from occupancy_view import occupancy_view

DIMS = [720,400]
VIEW = [0,0,*DIMS]
H = np.array([[53.,14.,164.],[0.,-25.,281.],[0.,.044,1.]])
R = "f"*64
Q = "b"*64
FIT=[(140,64),(350,50),(581,73),(599,183),(604,320),(167,321),(155,178),(348,335)]
CHECK=[(101,102),(292,73),(587,100),(120,279),(499,333),(614,283)]


def scene(seed):
    rng=np.random.default_rng(seed)
    image=np.array(rng.uniform(25,230,size=(DIMS[1],DIMS[0])),dtype="uint8")
    return Image.fromarray(image).filter(ImageFilter.GaussianBlur(1.05))


def shifted(im,dx,dy):
    return im.transform(im.size,Image.Transform.AFFINE,(1,0,-dx,0,1,-dy),
                        resample=Image.Resampling.BICUBIC,fillcolor=31)


def fixture():
    centers=[(0,0),(0,3),(0,6),(1,3),(2,4),(3,0),(3,6)]
    checks=[(0,1),(1,0),(2,3),(3,3),(3,5)]
    a=[]
    for role,rows in (("fit",centers),("check",checks)):
        a += [dict(role=role,row=r,col=c,px=project(H,[grid_point(r,c,0)])[0].tolist(),
                   evidence="reviewed_hex_center") for r,c in rows]
    profile=dict(source_sha256=R,frame_size=DIMS,viewport_xyxy_px=VIEW,
                 phase="planning",owner_alignment="near_same_as_screen",view="own",
                 orientation_reviewed=True,board=dict(rows=4,shifted_parity=0,anchors=a),
                 bench_slots=[dict(region="near_bench", screen_slot=2,evidence="reviewed_bench_polygon",
                                   polygon_px=[[205,321],[241,321],[241,344],[205,344]])])
    landmarks=dict(source_sha256=R,landmarks=[
        dict(key=f"{role}-{i}",role=role,xy_px=list(pair),patch_radius_px=10,search_radius_px=12,
             evidence="reviewed_static_arena_landmark")
        for role,ls in (("fit",FIT),("check",CHECK)) for i,pair in enumerate(ls)])
    return profile,landmarks


class Tests(unittest.TestCase):
    def setUp(self):
        self.p,self.l=fixture()
        self.original=scene(123)
        self.ref=load_reference(self.original,R,self.p,self.l)

    def test_recovers_translated_grid(self):
        d=register(self.ref,shifted(self.original,7,-4),Q,VIEW)
        self.assertEqual(d["geometry_status"],"registered_candidates_only")
        self.assertIsNone(d["frame_timestamp"])
        v=d["geometry"]["cells"][7*2+3]
        expected=project(H,[grid_point(2,3,0)])[0]+[7,-4]
        np.testing.assert_allclose(v["center_xy_px"],expected,atol=1e-5)
        self.assertEqual(v["occupancy_without_observation"],"unknown")
        self.assertGreaterEqual(d["geometry"]["withheld_count"],4)

    def test_resized_letterbox_and_camera_shift(self):
        first=shifted(self.original,-5,4)
        scaled=first.resize((1440,800),Image.Resampling.NEAREST)
        padded=Image.new("L",(1464,842),0);padded.paste(scaled,(12,21))
        d=register(self.ref,padded,Q,[12,21,1452,821])
        self.assertEqual(d["geometry_status"],"registered_candidates_only")
        actual=d["geometry"]["cells"][9]["center_xy_px"]
        expected=(project(H,[grid_point(1,2,0)])[0]+[-5,4]+.5)*2-.5+[12,21]
        np.testing.assert_allclose(actual,expected,atol=1.)

    def test_same_aspect_unrelated_image_abstains(self):
        d=register(self.ref,scene(12),Q,VIEW)
        self.assertEqual(d["registration_status"],"withheld")
        self.assertIsNone(d["geometry"])

    def test_shift_outside_predeclared_view_search_abstains(self):
        d=register(self.ref,shifted(self.original,41,-4),Q,VIEW)
        self.assertEqual(d["registration_status"],"withheld")

    def test_reference_bytes_and_viewport_checked(self):
        with self.assertRaisesRegex(ValueError,"mismatch"):
            load_reference(self.original,Q,self.p,self.l)
        with self.assertRaisesRegex(ValueError,"aspect"):
            register(self.ref,self.original,Q,[5,0,580,400])

    def test_reviewed_contact_cannot_promote_automatic_grid(self):
        point=project(H,[grid_point(1,1,0)])[0].tolist()
        x=dict(observation_id="contact-1",source_sha256=Q,frame_size=DIMS,
               point_xy_px=point, uncertainty_px=1.5, contact_visible="yes",
               anchor_kind="reviewed_contact",actor_kind="unit",actor_is_viewed_owner_unit=True,
               motion_state="stationary")
        out=register(self.ref,self.original,Q,VIEW,[x])
        self.assertEqual(out["owner_alignment"],"unknown")
        row=out["positions"][0]
        self.assertEqual(row["status"],"candidate_only")
        self.assertIsNone(row["cell"])
        self.assertIsNone(row["deployment_rc"])
        self.assertTrue(row["candidates"])


    def test_occupancy_preserves_board_and_bench_unknowns(self):
        px=project(H,[grid_point(1,1,0)])[0].tolist()
        x=dict(observation_id="verified-ground",point_xy_px=px,uncertainty_px=2.,
               anchor_kind="reviewed_contact",contact_visible="yes",motion_state="stationary",
               actor_kind="unit",actor_is_viewed_owner_unit=True)
        review=map_frame(self.p,R,DIMS,[x])
        data=occupancy_view(review)
        self.assertEqual(len(data["board"]),28)
        self.assertEqual(len(data["bench"]),1)
        self.assertEqual(sum(c["occupancy"]=="reviewed_stationary_unit" for c in data["board"]),1)
        self.assertTrue(all(c["empty"] is None for c in data["board"]+data["bench"]))
        register_result=register(self.ref,self.original,Q,VIEW,[x])
        weak=occupancy_view(register_result)
        self.assertEqual(weak["coverage"],"geometry_candidates_only")
        self.assertEqual(weak["owner_alignment"],"unknown")
        self.assertEqual(sum(c["occupancy"]=="possible_contact" for c in weak["board"]),1)
        self.assertFalse(any(c["occupancy"]=="reviewed_stationary_unit" for c in weak["board"]))
        self.assertEqual(weak["unresolved_observation_ids"],["verified-ground"])

    def test_multiple_static_contacts_do_not_pick_a_winner(self):
        px=project(H,[grid_point(1,1,0)])[0].tolist()
        o=dict(point_xy_px=px,uncertainty_px=2.,anchor_kind="reviewed_contact",
               contact_visible="yes",motion_state="stationary",actor_kind="unit",
               actor_is_viewed_owner_unit=True)
        d=occupancy_view(map_frame(self.p,R,DIMS,[dict(o,observation_id="a"),dict(o,observation_id="b")]))
        picked=[x for x in d["board"] if x["screen_rc"]==[1,1]][0]
        self.assertEqual(picked["occupancy"],"possible_contact")
        self.assertEqual(picked["candidate_observation_ids"],["a","b"])
        self.assertEqual(picked["planning_occupancy_observation_ids"],[])

    def test_all_withheld_landmarks_must_survive_scene(self):
        arr=np.asarray(self.original).copy()
        for x,y in CHECK:
            arr[y-21:y+22,x-21:x+22]=17
        d=register(self.ref,Image.fromarray(arr),Q,VIEW)
        self.assertEqual(d["registration_status"],"withheld")
        self.assertEqual(sum(a["role"]=="check" and a["accepted"] for a in d["landmarks"]),0)


if __name__=="__main__":
    unittest.main()
