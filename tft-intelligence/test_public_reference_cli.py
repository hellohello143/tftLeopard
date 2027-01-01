import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
SCRIPTS = (ROOT / "agent_catalog.py", ROOT / "reference" / "query_reference.py")


class PublicReferenceCLI(unittest.TestCase):
    def run_cli(self, script, database):
        return subprocess.run(
            [sys.executable, "-B", str(script), "--db", str(database), "stats"],
            capture_output=True, text=True, check=False,
        )

    def test_missing_db_is_actionable_without_creating_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "absent.sqlite"
            for script in SCRIPTS:
                with self.subTest(script=script.name):
                    proc = self.run_cli(script, db)
                    self.assertEqual(proc.returncode, 2)
                    self.assertIn("not found", proc.stderr)
                    self.assertIn("public source checkout does not ship", proc.stderr)
                    self.assertNotIn("Traceback", proc.stderr)
                    self.assertEqual(proc.stdout, "")
                    self.assertFalse(db.exists())

    def test_explicit_existing_db_preserves_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "fixture.sqlite"
            with sqlite3.connect(db) as c:
                c.executescript("""
                    create table records(corpus, scope);
                    insert into records values ('generated', 'synthetic');
                    create table corpus_metadata(corpus_name, metadata_json);
                    insert into corpus_metadata values ('generated', '{"count":1}');
                """)
            before = db.read_bytes()
            for script, expected in zip(SCRIPTS, (
                {"corpus": "generated", "scope": "synthetic", "rows": 1},
                {"corpus": "generated", "count": 1},
            )):
                with self.subTest(script=script.name):
                    proc = self.run_cli(script, db)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual(json.loads(proc.stdout), expected)
                    self.assertEqual(db.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
