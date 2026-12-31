"""Source-only tests; no project tools invoked."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import discover_v2 as d

class V2(unittest.TestCase):
    def setUp(self):self.doc=d.load()
    def test_actual_all_pins(self):
        z=d.discover(d.DEFAULT_ROOT,self.doc,include_rejected=True,verify=True)
        self.assertEqual(len(z["tools"]),23)
        self.assertEqual(z["source_read_count"]+z["base_registry_source_pin_checks"],55)
        self.assertTrue(all(v=="match" for t in z["tools"] for v in t["indexed_source_pin_status"].values()))
    def test_old_capabilities_preserved_prior_pending_now_published(self):
        z=d.discover(d.DEFAULT_ROOT,self.doc,{"id":"terminal-preflight"},verify=True)["tools"][0]
        self.assertEqual(z["status"],"supported")
        self.assertFalse(z["pending_release_dependency"])
        self.assertIsNotNone(z["read_only_argv_template"])
        old=json.loads((d.DEFAULT_ROOT/d.BASE_REGISTRY).read_text())
        self.assertEqual(len(old["tools"]),11)
        self.assertEqual(next(t["status"] for t in old["tools"] if t["id"]=="terminal-preflight"),"pending_dependency")
    def test_pending_and_rejected_distinct(self):
        z=d.discover(d.DEFAULT_ROOT,self.doc,{"task":"verify_source_release"},verify=True)["tools"]
        newer=next(t for t in z if t["id"]=="release-preflight-v2")
        self.assertEqual(newer["status"],"pending_dependency")
        self.assertTrue(newer["pending_release_dependency"])
        self.assertIsNone(newer["read_only_argv_template"])
        self.assertFalse(d.discover(d.DEFAULT_ROOT,self.doc,{"id":"spatial-rank-audit"})["tools"])
        r=d.discover(d.DEFAULT_ROOT,self.doc,{"id":"spatial-rank-audit"},include_rejected=True)["tools"][0]
        self.assertEqual(r["status"],"rejected_experiment")
    def test_default_no_tool_source_reads_or_templates(self):
        z=d.discover(d.DEFAULT_ROOT,self.doc)
        self.assertEqual(z["source_read_count"],0)
        self.assertTrue(all(r["read_only_argv_template"] is None for r in z["tools"]))
    def test_stale_dep_suppresses_argv(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            # Only one entrypoint present, its dependency pins are not satisfied.
            p=d.DEFAULT_ROOT/"tft-intelligence/workstreams/schema/field-availability/availability.py"
            q=root/p.relative_to(d.DEFAULT_ROOT);q.parent.mkdir(parents=True);shutil.copyfile(p,q)
            z=d.discover(root,self.doc,{"id":"atlas-field-availability"},verify=True)["tools"][0]
            self.assertIn("missing",z["indexed_source_pin_status"].values())
            self.assertIsNone(z["read_only_argv_template"])
    def test_base_registry_changes_refuse_load(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for p in (d.BASE_REGISTRY,d.BASE_CHECKER):
                q=root/p;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(d.DEFAULT_ROOT/p,q)
            d.load(root)
            (root/d.BASE_REGISTRY).write_text("{}")
            with self.assertRaises(ValueError):d.load(root)
    def test_new_statuses_enforced_and_no_exec_template(self):
        for field,value in (("status","production_qualified"),("read_only_argv_template",["bash","-c","cat"]),("depends_on",["nonexistent"])):
            doc=copy.deepcopy(self.doc);t=next(t for t in doc["tools"] if t["id"]=="atlas-field-availability");t[field]=value
            with self.assertRaises(ValueError):d.validate(doc)

if __name__=="__main__":unittest.main()
