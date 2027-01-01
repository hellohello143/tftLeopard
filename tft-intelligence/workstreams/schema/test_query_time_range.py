"""Generated CLI checks for the query timestamp boundary."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent

class QueryTimeRange(unittest.TestCase):
    def test_query_range_matches_sqlite_integer(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "db.sqlite")
            subprocess.run([sys.executable, str(HERE / "tftdb.py"), "demo", db],
                           check=True, capture_output=True)
            for tool in ("state_at", "events_to"):
                for at in (2**63-1, 2**63):
                    with self.subTest(tool=tool, at=at):
                        proc = subprocess.run([sys.executable, str(HERE / "agent_query.py"),
                                               "--db", db, "--game", "game-A", "--pov", "pA",
                                               "--cutoff", str(2**63)],
                                              input=json.dumps({"name":tool,"arguments":{"at_ms":at}}),
                                              text=True, capture_output=True)
                        if at < 2**63:
                            self.assertEqual(proc.returncode, 0, proc.stderr)
                            self.assertIn("result", json.loads(proc.stdout))
                        else:
                            self.assertEqual(proc.returncode, 2, proc.stderr)
                            self.assertFalse(proc.stdout)
                            self.assertEqual(json.loads(proc.stderr)["error"],
                                             "as-of exceeds SQLite INTEGER range")
