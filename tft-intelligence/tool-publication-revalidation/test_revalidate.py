"""Synthetic recursive trees and published-status overlays; no indexed tool execution."""
import copy
import unittest
import revalidate as r

HEAD="a"*40;TREE="b"*40
class Revalidation(unittest.TestCase):
    def setUp(self):self.doc=r.registry.load()
    def tree(self,skip=None,changes=None):
        skip=skip or set();changes=changes or {};entries={}
        for path,p in self.doc["pins"].items():
            if path in skip:continue
            parts=path.split("/")
            for i in range(1,len(parts)):
                x="/".join(parts[:i]);entries[x]={"path":x,"type":"tree","mode":"040000","sha":"c"*40}
            entries[path]={"path":path,"type":"blob","mode":"100644","sha":p["git_blob_sha1"],"size":p["bytes"]}
            entries[path].update(changes.get(path,{}))
        return {"sha":TREE,"truncated":False,"tree":list(entries.values())}
    def run_report(self,tree=None):
        return r.revalidate(self.doc,tree or self.tree(),HEAD,TREE)
    def tool(self,out,id):return next(x for x in out["tools"] if x["id"]==id)
    def test_pending_now_resolved_does_not_promote_status(self):
        z=self.run_report()
        t=self.tool(z,"release-preflight-v2")
        self.assertTrue(t["prior_pending_publication_resolved"])
        self.assertEqual(t["prior_pending_pins_current"],2)
        self.assertEqual(t["registry_status_unchanged"],"pending_dependency")
        self.assertEqual(z["unique_current_exact_pins"],55)
        self.assertFalse(z["publication_authorized"])
    def test_missing_pending_holds_publication(self):
        path="tft-intelligence/release-preflight-v2/verify_packages_v2.py"
        z=self.run_report(self.tree(skip={path}));t=self.tool(z,"release-preflight-v2")
        self.assertEqual(t["publication_state"],"missing_source_pins")
        self.assertFalse(t["prior_pending_publication_resolved"])
    def test_transitive_pinned_parent_stale(self):
        path="tft-intelligence/release-preflight/verify_packages.py"
        z=self.run_report(self.tree(changes={path:{"sha":"f"*40}}))
        for k in ("release-preflight","release-preflight-v2"):
            self.assertEqual(self.tool(z,k)["publication_state"],"stale_or_conflicting_source_pins")
        self.assertFalse(self.tool(z,"release-preflight-v2")["prior_pending_publication_resolved"])
    def test_modes_and_lengths(self):
        path="tft-vnext-train/paired-component-audit/paired_eval.py"
        for attrs in ({"mode":"120000"},{"size":1}):
            z=self.run_report(self.tree(changes={path:attrs}))
            self.assertEqual(self.tool(z,"paired-hud-audit")["stale_or_conflicting_pins"],1)
    def test_trusted_binding_and_complete_tree_guard(self):
        tree=self.tree()
        with self.assertRaises(ValueError):r.revalidate(self.doc,tree,HEAD,"d"*40)
        tree["truncated"]=True
        with self.assertRaises(ValueError):self.run_report(tree)
    def test_rejected_stays_rejected_and_descriptor_separate(self):
        z=r.revalidate(self.doc,self.tree(),HEAD,TREE,r.descriptor_pins())
        t=self.tool(z,"spatial-rank-audit")
        self.assertEqual(t["registry_status_unchanged"],"rejected_experiment")
        self.assertEqual(t["publication_state"],"all_indexed_sources_current")
        self.assertEqual(set(z["registry_descriptors_publication"].values()),{"absent"})
        self.assertFalse(z["registry_mutated"])
        self.assertFalse(z["local_tool_sources_checked"])

if __name__=="__main__":unittest.main()
