"""Generated catalog input/legacy read controls; no real source data."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parent / "agent_catalog.py"

class CatalogDuplicates(unittest.TestCase):
    def test_duplicate_source_keys_preserve_existing_catalog(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = root / "catalog.sqlite"
            src = root / "sources"
            files = {
                "workstreams/ontology/fields.json": '[{"field_id":"fixture.field"}]',
                "workstreams/items/item_event_ontology.json": '{"event_types":[{"id":"fixture.event"}]}',
                "reference/riot_static/entities.jsonl": "",
            }
            for name in ("riot_items", "community_item_definitions", "item_recipes", "mutator_index", "patch_19_2_item_changes"):
                files["workstreams/items/"+name+".jsonl"] = ""
            for name in ("omni_tft_video_index", "omni_tft_evidence_locators"):
                files["workstreams/acquisition/reference/"+name+".jsonl"] = ""
            for p, body in files.items():
                q = src / p
                q.parent.mkdir(parents=True, exist_ok=True)
                q.write_text(body)
            cmd = [sys.executable, "-B", str(CLI), "--db", str(out), "build", "--source-root", str(src)]
            good = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(good.stdout), {"field":1, "item_event":1})
            before = out.read_bytes()
            for name, bad in (
                ("workstreams/ontology/fields.json", '[{"field_id":"first","field_id":"second"}]'),
                ("workstreams/items/riot_items.jsonl", '{"ref":"fixture.item","nested":{"value":1,"value":2}}\n'),
            ):
                with self.subTest(name=name):
                    (src/name).write_text(bad)
                    p = subprocess.run(cmd, capture_output=True, text=True)
                    self.assertEqual(p.returncode, 2, p.stderr)
                    self.assertIn("duplicate JSON key", p.stderr)
                    self.assertFalse(p.stdout)
                    self.assertEqual(out.read_bytes(), before)
                    self.assertEqual(list(root.glob("*.sqlite")), [out])
                    (src/name).write_text(files[name])

    def test_legacy_duplicate_payload_refused(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "legacy.sqlite"
            with sqlite3.connect(db) as conn:
                conn.execute("CREATE TABLE records(corpus,key,scope,path,payload)")
                conn.execute("INSERT INTO records VALUES('field','k','scope','src',?)",
                             ('{"nested":{"value":1,"value":2}}',))
            p = subprocess.run([sys.executable, "-B", str(CLI), "--db", str(db), "get", "field", "k"],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertIn("Catalog contains invalid JSON", p.stderr)
            self.assertFalse(p.stdout)
