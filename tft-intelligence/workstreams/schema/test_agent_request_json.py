"""Generated CLI integration controls for the tool-request JSON contract."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class StrictAgentRequest(unittest.TestCase):
    def test_duplicates_are_not_silently_reinterpreted(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "fixture.sqlite")
            subprocess.run([sys.executable, str(HERE / "tftdb.py"), "demo", db],
                           check=True, capture_output=True)
            cmd = [sys.executable, str(HERE / "agent_query.py"),
                   "--db", db, "--mode", "research"]
            good = subprocess.run(cmd, input='{"name":"describe_release","arguments":{}}',
                                  text=True, capture_output=True, check=True)
            self.assertIn("release", json.loads(good.stdout)["result"])
            for request in (
                '{"name":"trace_evidence","name":"describe_release","arguments":{}}',
                '{"name":"describe_release","arguments":{"extra":1},"arguments":{}}',
                '{"name":"trace_evidence","arguments":{"id":"a","id":"b","kind":"fact"}}',
            ):
                with self.subTest(request=request):
                    result = subprocess.run(cmd, input=request, text=True, capture_output=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertEqual(json.loads(result.stderr)["error"],
                                     "duplicate JSON tool request key")
