from copy import deepcopy
import hashlib,io,unittest
from PIL import Image
from content_binding import bind_content,export_content_bound
from export_positions import export_position_records,load_reference
from test_export_positions import Tests as Fixture
from test_arena_registration import fixture,scene

class ContentTests(unittest.TestCase):
    def setUp(self):
        self.t=Fixture(); self.t.setUp()
    def old(self,family):
        t=self.t
        return export_position_records(t.img,t.sha,profile=t.profile,hints=t.hints,scene=t.scene,review=t.review,source_family=family,private=False)
    def test_group_collision_and_idempotence(self):
        a,x=self.old("generated-a");b,y=self.old("generated-b")
        self.assertEqual(x["release_id"],y["release_id"])
        self.assertNotEqual(x["stills"][0]["group_id"],y["stills"][0]["group_id"])
        old=deepcopy((a,x))
        p,m,r=bind_content(a,x); q,n,s=bind_content(b,y)
        self.assertNotEqual(r,s)
        self.assertEqual((a,x),old)
        self.assertEqual(p["frame"]["still_id"],q["frame"]["still_id"])
        self.assertEqual(p["frame"]["atlas_release_id"],m["release_id"])
        self.assertEqual(bind_content(p,m),(p,m,r))
        self.assertEqual(p["slots"],a["slots"])
        self.assertEqual(m["claims"],x["claims"])
    def test_actual_registration_viewport_collision(self):
        def sha(im):
            stream=io.BytesIO();im.save(stream,format="PNG");return hashlib.sha256(stream.getvalue()).hexdigest()
        p,l=fixture();refimg=scene(123);rs=sha(refimg);p["source_sha256"]=l["source_sha256"]=rs
        ref=load_reference(refimg,rs,p,l)
        im=Image.new("RGB",(1440,400));im.paste(refimg,(0,0));im.paste(refimg,(720,0));sh=sha(im)
        hints=dict(source_sha256=sh,frame_size=list(im.size),coordinates="source_pixel_xyxy_half_open",candidates=[])
        def reg(view): return export_position_records(im,sh,reference=ref,query_viewport=view,hints=hints,source_family="same-source",private=False)
        a,x=reg([0,0,720,400]);b,y=reg([720,0,1440,400])
        self.assertEqual(a["frame"]["geometry_status"],"registered_candidates_only")
        self.assertEqual(b["frame"]["geometry_status"],"registered_candidates_only")
        self.assertEqual(x["release_id"],y["release_id"])
        self.assertNotEqual(bind_content(a,x)[2],bind_content(b,y)[2])
    def test_mismatches(self):
        d,a=self.old("generated-a")
        for mutation in (
            lambda p:p["frame"].update(atlas_release_id="different"),
            lambda p:p["frame"].update(schema_version="other"),
            lambda p:p["frame"].update(viewport_xyxy_px=[1,1,3,3]),
            lambda p:p["slots"][0].update(atlas_claim_id="missing"),
            lambda p:p["body_observations"][0].update(source_sha256="f"*64),
            lambda p:p["panel_body_interface"]["frame"].update(source_sha256="f"*64)):
            bad=deepcopy(d);mutation(bad)
            with self.assertRaises(ValueError):bind_content(bad,a)

if __name__=="__main__":unittest.main()
