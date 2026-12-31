"""Generated source/manifest/tree tests, plus a real local hash-only package check."""
import json
from pathlib import Path
import tempfile
import unittest
import verify_packages as v

P="tft-intelligence/example-tool"
class Packages(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.f=P+"/source.py";self.put(self.f,b"print('hello')\n")
        self.m=P+"/PUBLIC-FILES.json";self.manifest(self.m,[self.pin(self.f)])
    def put(self,p,b):
        f=self.root/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    def payload(self,p):return v.hashes((self.root/p).read_bytes())
    def pin(self,p,rel=None):
        x=self.payload(p);del x["git_blob_sha1"]
        return {"path":rel or Path(p).name,**x}
    def manifest(self,p,files,**kw):self.put(p,json.dumps({"scope":"generated test","files":files,**kw}).encode())
    def tree(self,entries):
        out={}
        for path,mode,sha in entries:
            parts=path.split("/")
            for i in range(1,len(parts)):
                k="/".join(parts[:i]);out[k]={"path":k,"mode":"040000","type":"tree","sha":"a"*40}
            out[path]={"path":path,"mode":mode,"type":"blob","sha":sha}
        return {"sha":"b"*40,"truncated":False,"tree":list(out.values())}
    def verify(self,ms=None,tree=None,legacy=False):return v.verify(self.root,ms or [self.m],tree,legacy)
    def test_no_tree_never_full_verification(self):
        z=self.verify()
        self.assertTrue(z["local_hashes_match"])
        self.assertFalse(z["verified_against_tree_and_dependencies"])
        self.assertFalse(z["publication_authorized"])
    def test_identical_and_new_tree_without_overwrite(self):
        tree=self.tree([(self.f,"100644",self.payload(self.f)["git_blob_sha1"])])
        z=self.verify(tree=tree)
        self.assertTrue(z["verified_against_tree_and_dependencies"])
        self.assertEqual(z["files"][0]["tree_status"],"published_identical")
        self.assertEqual(self.verify(tree=self.tree([]))["files"][0]["tree_status"],"absent_in_trusted_tree")
        for mode,sha in (("100644","f"*40),("120000",self.payload(self.f)["git_blob_sha1"])):
            with self.assertRaises(v.Reject):self.verify(tree=self.tree([(self.f,mode,sha)]))
    def test_duplicate_and_conflicts(self):
        q=P+"/PUBLIC-SECOND-ALLOWLIST.json";self.manifest(q,[self.pin(self.f)])
        self.assertEqual(self.verify([self.m,q])["duplicate_exact_entries"],1)
        self.manifest(q,[self.pin(self.f)|{"sha256":"0"*64}])
        with self.assertRaises(v.Reject): self.verify([self.m,q])
        self.manifest(q,[self.pin(self.f),self.pin(self.f)])
        with self.assertRaises(v.Reject): self.verify([q])
    def test_dependencies_must_be_selected_or_published(self):
        dep="tft-intelligence/deps/helper.py";self.put(dep,b"# source\n")
        self.manifest(self.m,[self.pin(self.f)],existing_dependency_pins=[self.pin(dep,"../deps/helper.py")])
        z=self.verify(tree=self.tree([]));self.assertEqual(z["unresolved_dependencies"],1)
        self.assertFalse(z["verified_against_tree_and_dependencies"])
        q="tft-intelligence/deps/PUBLIC-FILES.json";self.manifest(q,[self.pin(dep)])
        self.assertTrue(self.verify([self.m,q],self.tree([]))["verified_against_tree_and_dependencies"])
        self.assertTrue(self.verify(tree=self.tree([(dep,"100644",self.payload(dep)["git_blob_sha1"])]))["verified_against_tree_and_dependencies"])
        self.put(dep,b"# stale\n")
        with self.assertRaises(v.Reject):self.verify()
    def test_path_escape_symlink_restricted_media(self):
        for path in ("../source.py","/tmp/file.py","private/source.py","photo.png",".git/config.json"):
            self.manifest(self.m,[self.pin(self.f)|{"path":path}])
            with self.assertRaises(v.Reject):self.verify()
        self.manifest(self.m,[self.pin(self.f)])
        f=self.root/self.f;f.unlink();f.symlink_to("/etc/passwd")
        with self.assertRaises(v.Reject):self.verify()
    def test_binary_and_unpinned_legacy(self):
        self.put(self.f,b"\x89PNG\x00")
        self.manifest(self.m,[self.pin(self.f)])
        with self.assertRaises(v.Reject):self.verify()
        self.put(self.f,b"# test\n")
        e=self.pin(self.f);del e["bytes"];self.manifest(self.m,[e])
        with self.assertRaises(v.Reject):self.verify()
        self.assertFalse(self.verify(tree=self.tree([]),legacy=True)["verified_against_tree_and_dependencies"])
    def test_tree_truncation_and_casefold_collision(self):
        t=self.tree([]);t["truncated"]=True
        with self.assertRaises(v.Reject):self.verify(tree=t)
        t=self.tree([(self.f.upper(),"100644",self.payload(self.f)["git_blob_sha1"])])
        with self.assertRaises(v.Reject):self.verify(tree=t)
        t=self.tree([(self.f,"100644",self.payload(self.f)["git_blob_sha1"])])
        t["tree"]=t["tree"][-1:]
        with self.assertRaises(v.Reject):self.verify(tree=t)
    def test_capability_pending_dependency(self):
        reg=v.CAPABILITY_REGISTRY;dep="tft-vision-next/deps/preflight.py";self.put(dep,b"# pending\n")
        self.put(reg,json.dumps({"schema_version":1,"pins":{dep:self.payload(dep)|{"provenance":"pending_dependency"}}}).encode())
        q=str(Path(reg).parent/"PUBLIC-FILES.json");self.manifest(q,[self.pin(reg)])
        z=self.verify([q],self.tree([]))
        self.assertEqual(z["unresolved_dependencies"],1)
        m=str(Path(dep).parent/"PUBLIC-FILES.json");self.manifest(m,[self.pin(dep)])
        self.assertTrue(self.verify([q,m],self.tree([]))["verified_against_tree_and_dependencies"])

if __name__=="__main__":unittest.main()
