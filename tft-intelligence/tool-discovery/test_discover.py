import copy
import pathlib
import tempfile
import unittest
import discover as d

class Discovery(unittest.TestCase):
    def setUp(self):self.doc=d.load()
    def test_default_metadata_only(self):
        out=d.discover(d.DEFAULT_ROOT,self.doc)
        self.assertEqual(len(out["tools"]),10)
        self.assertEqual(out["source_read_count"],0)
        self.assertTrue(all(t["read_only_argv_template"] is None for t in out["tools"]))
    def test_exact_filters_and_rejected_explicit(self):
        out=d.discover(d.DEFAULT_ROOT,self.doc,{"task":"evaluate_hud"},include_rejected=True)
        self.assertEqual({t["status"] for t in out["tools"]},{"experimental_opt_in","rejected_experiment"})
        self.assertEqual(d.discover(d.DEFAULT_ROOT,self.doc,{"status":"rejected_experiment"})["tools"],[])
        with self.assertRaises(ValueError):d.discover(d.DEFAULT_ROOT,self.doc,{"status":"verified_95_percent"})
    def test_actual_curated_source_pins(self):
        z=d.discover(d.DEFAULT_ROOT,self.doc,include_rejected=True,verify=True)
        self.assertEqual(z["source_read_count"],25)
        self.assertEqual({v for t in z["tools"] for v in t["indexed_source_pin_status"].values()},{"match"})
        for t in z["tools"]:
            if t["access"]!="read_local": self.assertIsNone(t["read_only_argv_template"])
        pre=next(t for t in z["tools"] if t["id"]=="terminal-preflight")
        self.assertTrue(pre["pending_release_dependency"])
    def test_missing_and_stale_pin_masks_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            t=self.doc["tools"][0]
            p=root/t["source_files"][0];p.parent.mkdir(parents=True);p.write_text("different")
            o=d.discover(root,self.doc,{"id":t["id"]},verify=True)["tools"][0]
            self.assertEqual(set(o["indexed_source_pin_status"].values()),{"missing","mismatch"})
            self.assertIsNone(o["read_only_argv_template"])
    def test_symlink_is_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            path=self.doc["tools"][0]["source_files"][0]
            p=root/path;p.parent.mkdir(parents=True);p.symlink_to(d.DEFAULT_ROOT/path)
            self.assertEqual(d.verify_one(root,path,self.doc["pins"][path]),"symlink_rejected")
    def test_schema_and_template_boundaries(self):
        for path in (".","/tmp/a.py","../a.py","tft-intelligence/private/a.py","tft-intelligence//a.py","tft-intelligence/a.sqlite"):
            self.assertFalse(d.valid_path(path))
        for key,val in (("status","trained"),("read_only_argv_template",["bash","-c","echo"]),("depends_on",["absent"]),("source_files",["../other.py"])):
            bad=copy.deepcopy(self.doc);bad["tools"][0][key]=val
            with self.assertRaises(ValueError):d.validate(bad)
        bad=copy.deepcopy(self.doc);bad["tools"][0]["depends_on"]=[bad["tools"][1]["id"]]
        bad["tools"][1]["depends_on"]=[bad["tools"][0]["id"]]
        with self.assertRaises(ValueError):d.validate(bad)

if __name__=="__main__":unittest.main()
