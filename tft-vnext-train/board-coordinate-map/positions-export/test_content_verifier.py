"""Generated regressions for point-of-use verification; no source media."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from test_export_positions import Tests
from export_positions import export_position_records
from content_binding import bind_content
from content_verifier import verify_bound_content,verify_bound_sqlite
from still_store import build

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.fixture=Tests();self.fixture.setUp()
        self.p,self.a,self.r=self.bound("family-a")
    def bound(self,family,private=False):
        t=self.fixture
        return bind_content(*export_position_records(t.img,t.sha,profile=t.profile,hints=t.hints,scene=t.scene,review=t.review,source_family=family,private=private))
    def test_actual_stored_pair_roundtrip(self):
        with TemporaryDirectory() as directory:
            path=Path(directory)/"atlas.sqlite"
            build(self.a,path)
            self.assertTrue(verify_bound_sqlite(self.p,path,self.r))
        self.assertTrue(verify_bound_content(self.p,self.a,self.r))
    def test_payload_change_with_unchanged_ids_refused(self):
        p=deepcopy(self.p)
        p["slots"][0]["polygon_px"][0][0]+=1
        self.assertEqual(p["frame"]["atlas_release_id"],self.a["release_id"])
        with self.assertRaises(ValueError):
            verify_bound_content(p,self.a,self.r)
    def test_receipt_and_link_identity_refused(self):
        p,a,r=self.bound("family-b")
        self.assertTrue(verify_bound_content(p,a,r))
        with self.assertRaises(ValueError):verify_bound_content(p,a,self.r)
        # A mistaken importer can synchronize IDs but not recreate full digest.
        a["release_id"]=self.a["release_id"]
        with self.assertRaises(ValueError):verify_bound_content(self.p,a,self.r)
        p,a=deepcopy(self.p),deepcopy(self.a)
        p["frame"]["atlas_release_id"]=a["release_id"]="release_"+"0"*24
        with self.assertRaises(ValueError):verify_bound_content(p,a,self.r)
        bad=deepcopy(self.r);bad["payload_sha256"]=bad["payload_sha256"][:24]+"0"*40
        with self.assertRaises(ValueError):verify_bound_content(self.p,self.a,bad)
    def test_private_local_gate(self):
        p,a,r=self.bound("family-private",private=True)
        with TemporaryDirectory() as directory:
            path=Path(directory)/"private.sqlite"
            build(a,path,private=True)
            with self.assertRaises(ValueError):verify_bound_sqlite(p,path,r)
            self.assertTrue(verify_bound_sqlite(p,path,r,private_local=True))
if __name__=="__main__":unittest.main()
