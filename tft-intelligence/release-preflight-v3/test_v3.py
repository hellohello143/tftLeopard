"""Generated public-only dependency lock tests, no runtime/ledger access."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import verify_packages_v3 as v

BASE="tft-intelligence/generated"
class V3(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.m=BASE+"/PUBLIC-FILES.json";self.source=BASE+"/main.py"
        self.dep="tft-intelligence/other/helper.py";self.req="tft-intelligence/other/requirements-core.txt"
        self.put(self.source,b"# main\n");self.put(self.dep,b"# helper\n");self.put(self.req,b"# generated requirements\n")
        self.lock=BASE+"/DEPENDENCIES.lock"
    def put(self,p,b):
        q=self.root/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
    def digest(self,p):return hashlib.sha256((self.root/p).read_bytes()).hexdigest()
    def entry(self,p):
        q=self.root/p
        return {"path":q.name,"sha256":self.digest(p),"bytes":q.stat().st_size}
    def manifest(self,files=None,**kw):
        self.put(self.m,json.dumps({"scope":"generated","files":files or [self.entry(self.source)],**kw}).encode())
    def prepare(self,raw=None,lock=None,**kw):
        lock=lock or self.lock
        if raw is None:raw=(self.digest(self.dep)+"  ../other/helper.py\n"+self.digest(self.req)+"  ../other/requirements-core.txt\n").encode()
        self.put(lock,raw);self.manifest([self.entry(self.source),self.entry(lock)],**kw)
        return {lock:self.digest(lock)}
    def verify(self,pins=None,tree=None):return v.verify(self.root,[self.m],tree_doc=tree,reviewed_locks=pins)
    def test_valid_public_dependency_requirements_and_pending(self):
        pins=self.prepare();z=self.verify(pins)
        self.assertEqual(z["schema_version"],3)
        self.assertEqual(z["dependency_locks"][0]["public_source_pins"],2)
        self.assertEqual(z["unresolved_dependencies"],2)
        self.assertEqual(z["protected_ledger_pins_not_checked"],0)
        self.assertFalse(z["runtime_prerequisites_verified"])
        self.assertFalse(z["verified_against_tree_and_dependencies"])
    def test_same_package_dependency_pins_full_tree_success(self):
        pins=self.prepare()
        path="tft-intelligence/other/PUBLIC-FILES.json"
        self.put(path,json.dumps({"scope":"generated","files":[self.entry(self.dep),self.entry(self.req)]}).encode())
        z=v.verify(self.root,[self.m,path],tree_doc={"sha":"a"*40,"truncated":False,"tree":[]},reviewed_locks=pins)
        self.assertEqual(z["unresolved_dependencies"],0)
        self.assertTrue(z["verified_against_tree_and_dependencies"])
        self.assertFalse(z["publication_authorized"])
    def test_lock_approval_name_and_hash(self):
        pins=self.prepare()
        with self.assertRaises(v.Reject):self.verify()
        with self.assertRaises(v.Reject):self.verify({self.lock:"0"*64})
        alt=BASE+"/ANY.lock";pins=self.prepare(lock=alt)
        with self.assertRaises(v.Reject):self.verify(pins)
    def test_forbidden_runtime_private_and_unknown_refs(self):
        for ref in ("../private/ledger.json","../private/../other/helper.py","../other/font.ttc","../other/binary.dll",
                    "../other/anything.txt","../other/metadata.json","/etc/passwd","../../outside.py",
                    "../other/../other/../../../escape.py"):
            pins=self.prepare(("a"*64+"  "+ref+"\n").encode())
            with self.assertRaises(v.Reject):self.verify(pins)
    def test_malformed_duplicate_and_case_alias(self):
        for raw in (b"not-a-hash\n",(self.digest(self.dep)+" ../other/helper.py\n").encode(),
                    (self.digest(self.dep)+"  ../other/helper.py\r\n").encode(),
                    (self.digest(self.dep)+"  ../other/helper.py").encode(),
                    (self.digest(self.dep)+"  ../other/helper.py\n"+self.digest(self.dep)+"  ../other/Helper.py\n").encode()):
            with self.assertRaises(v.Reject):self.verify(self.prepare(raw))
    def test_stale_missing_conflicting_source(self):
        pins=self.prepare(existing_workspace_dependencies={self.dep:"b"*64})
        with self.assertRaises(v.Reject):self.verify(pins)
        pins=self.prepare();self.put(self.dep,b"# stale\n")
        with self.assertRaises(v.Reject):self.verify(pins)
        (self.root/self.dep).unlink()
        with self.assertRaises(v.Reject):self.verify(pins)
    def test_original_protocol_semantics_unchanged(self):
        proto=BASE+"/PROTOCOL.lock"
        pins=self.prepare((self.digest(self.source)+"  main.py\n"+"b"*64+"  ../private/never-open.json\n").encode(),lock=proto)
        z=self.verify(pins)
        self.assertEqual(len(z["protocol_locks"]),1)
        self.assertEqual(z["dependency_locks"],[])
        self.assertEqual(z["protected_ledger_pins_not_checked"],1)
        self.assertNotIn("never-open",json.dumps(z))
        self.assertNotIn("b"*64,json.dumps(z))

if __name__=="__main__":unittest.main()
