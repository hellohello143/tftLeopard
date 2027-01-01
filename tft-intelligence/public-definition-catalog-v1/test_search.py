"""Isolated subprocess tests with the public two-dictionary source closure."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = ("workstreams/ontology/fields.json", "workstreams/items/item_event_ontology.json")


class PublicDefinitionSearch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "tft-intelligence"
        self.tool = self.root / "public-definition-catalog-v1/search.py"
        self.tool.parent.mkdir(parents=True)
        shutil.copyfile(HERE / "search.py", self.tool)
        for rel in FILES:
            dst = self.root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, dst)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(self.tool), *args],
                              cwd=self.tmp.name, capture_output=True, text=True)

    def data(self, *args):
        run = self.run_cli(*args)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def snapshot(self):
        return {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.root.rglob("*") if p.is_file()}

    def test_describe_returns_explicit_partial_coverage_without_db(self):
        before = self.snapshot()
        out = self.data("describe")
        self.assertFalse(out["coverage"]["complete_full_catalog"])
        self.assertTrue(out["coverage"]["not_match_observations"])
        self.assertEqual(out["coverage"]["available_corpora"], {"field":359, "item_event":32})
        self.assertEqual(len(out["coverage"]["excluded_full_catalog_corpora"]), 8)
        self.assertEqual(out["records"], [])
        self.assertEqual(self.snapshot(), before)

    def test_item_search_preserves_evidence_and_exact_get(self):
        out = self.data("search", "reforge", "--corpus", "item_event")
        self.assertEqual(out["total_matches"], 1)
        record = out["records"][0]
        self.assertEqual(record["key"], "item_reforged")
        self.assertEqual(record["source_path"], FILES[1])
        self.assertIn("minimum_evidence", record["record"])
        self.assertEqual(self.data("get", "item_event", "item_reforged")["records"], [record])

    def test_bounded_deterministic_field_search_and_empty_result(self):
        a = self.data("search", "gold", "--limit", "2", "--corpus", "field")
        self.assertGreater(a["total_matches"], 2)
        self.assertEqual(a["returned"], 2)
        self.assertTrue(a["truncated"])
        self.assertEqual(a, self.data("search", "GOLD", "--limit", "2", "--corpus", "field"))
        self.assertTrue(all(r["corpus"] == "field" for r in a["records"]))
        empty = self.data("search", "zznoexistfieldxnotarealword")
        self.assertEqual(empty["total_matches"], 0)
        self.assertFalse(empty["coverage"]["complete_full_catalog"])

    def test_wrong_or_missing_source_fails_before_output(self):
        path = self.root / FILES[1]
        raw = path.read_bytes()
        path.write_bytes(raw + b"\n")
        run = self.run_cli("search", "gold")
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")
        self.assertIn("differs from v1 pin", run.stderr)
        path.unlink()
        run = self.run_cli("describe")
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")
        self.assertIn("Missing or redirected", run.stderr)

    def test_invalid_scope_empty_query_or_limit_fails(self):
        for args in (("search", "..."), ("search", "gold", "--limit", "101"),
                     ("search", "gold", "--corpus", "static_entity"),
                     ("get", "external_question", "x")):
            with self.subTest(args=args):
                run = self.run_cli(*args)
                self.assertEqual(run.returncode, 2)
                self.assertEqual(run.stdout, "")


if __name__ == "__main__":
    unittest.main()
