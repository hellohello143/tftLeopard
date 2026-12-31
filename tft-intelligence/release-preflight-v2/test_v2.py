"""Generated manifests and ledgers only. Private reference files deliberately absent."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import verify_packages_v2 as v

BASE="tft-intelligence/generated-package"
class V2(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.p=BASE+"/PUBLIC-FILES.json";self.src=BASE+"/source.py"
        self.put(self.src,b"# generated\n")
        self.lock=BASE+"/PROTOCOL.lock"
        self.priv="../private/never-open.json"
        self.default_font={"Generated-Regular.ttc":"a"*64}
    def put(self,path,raw):
        p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    def entry(self,path):
        b=(self.root/path).read_bytes();return {"path":Path(path).name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
    def manifest(self,files=None,**kw):
        self.put(self.p,json.dumps({"scope":"generated test","files":files or [self.entry(self.src)],**kw}).encode())
    def prepare_lock(self,raw=None):
        if raw is None:
            raw=(self.entry(self.src)["sha256"]+"  source.py\n"+"b"*64+"  "+self.priv+"\n").encode()
        self.put(self.lock,raw)
        self.manifest([self.entry(self.src),self.entry(self.lock)])
        return {self.lock:hashlib.sha256(raw).hexdigest()}
    def verify(self,reviewed=None,tree=None):
        return v.verify(self.root,[self.p],tree_doc=tree,reviewed_locks=reviewed)
    def test_workspace_dependency_and_runtime_font(self):
        dep="tft-vision-next/generated/helper.py";self.put(dep,b"# generated\n")
        self.manifest(existing_workspace_dependencies={dep:self.entry(dep)["sha256"]},font_sha256=self.default_font)
        z=self.verify()
        self.assertEqual(z["unresolved_dependencies"],1)
        self.assertEqual(z["external_runtime_fonts"][0]["status"],"not_checked")
        self.assertFalse(z["runtime_prerequisites_verified"])
        self.assertNotIn("font",z["dependencies"][0]["path"])
    def test_absent_private_ledger_never_opened_and_path_not_echoed(self):
        reviewed=self.prepare_lock()
        z=self.verify(reviewed)
        self.assertEqual(z["protected_ledger_pins_not_checked"],1)
        self.assertEqual(z["unresolved_dependencies"],0)
        self.assertFalse(z["runtime_prerequisites_verified"])
        self.assertNotIn("never-open",json.dumps(z))
        self.assertNotIn("b"*64,json.dumps(z))
    def test_lock_review_gate_and_mismatch(self):
        approved=self.prepare_lock()
        with self.assertRaises(v.Reject):self.verify()
        with self.assertRaises(v.Reject):self.verify({self.lock:"c"*64})
        z=self.verify(approved,{"sha":"a"*40,"truncated":False,"tree":[]})
        self.assertTrue(z["verified_against_tree_and_dependencies"])
        self.assertFalse(z["runtime_prerequisites_verified"])
        self.assertFalse(z["publication_authorized"])
    def test_reject_nonhash_lock_or_private_media(self):
        for raw in (b"arbitrary text\n",("a"*64+"  /tmp/secret.json\n").encode(),
                    ("a"*64+"  ../private/raw.png\n").encode(),("a"*64+"  ../../escape.py\n").encode(),
                    ("a"*64+"  source.py\n"+"a"*64+"  source.py\n").encode()):
            with self.assertRaises(v.Reject):self.verify(self.prepare_lock(raw))
    def test_no_runtime_path_or_workspace_private_refs(self):
        for font in ("../../private/font.ttc","/tmp/font.ttc","foo.png"):
            self.manifest(font_sha256={font:"c"*64})
            with self.assertRaises(v.Reject):self.verify()
        for dep in ("../source.py","tft-intelligence/private/ledger.json","tft-intelligence/media/x.png"):
            self.manifest(existing_workspace_dependencies={dep:"a"*64})
            with self.assertRaises(v.Reject):self.verify()
    def test_packaged_public_reference_must_hash_match(self):
        reviewed=self.prepare_lock()
        self.put(self.src,b"# different\n")
        with self.assertRaises(v.Reject):self.verify(reviewed)
    def test_v1_ordinary_manifest_compatibility(self):
        self.manifest()
        z=self.verify(tree={"sha":"a"*40,"truncated":False,"tree":[]})
        self.assertTrue(z["verified_against_tree_and_dependencies"])
        self.assertEqual(z["external_runtime_fonts"],[])
        self.assertEqual(z["schema_version"],2)

if __name__=="__main__":unittest.main()
