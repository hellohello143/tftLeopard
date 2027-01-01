"""Generated CLI coverage for frame evidence at a source segment's endpoint."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


def boundary_fixture(claim, segment, start, end):
    data = json.loads((HERE / "example/release.json").read_text(encoding="utf-8"))
    data["relations"] = [row for row in data["relations"]
                         if claim not in (row["left_fact_id"], row["right_fact_id"])]
    fact = next(row for row in data["facts"] if row["id"] == claim)
    fact.update(value=73, start_ms=end, end_ms=end + 1, available_ms=end)
    evidence = dict(id="boundary-control", game_id="game-A", source_id="src-frames",
                    segment_id=segment, src_start_ms=start, src_end_ms=end,
                    bbox=None, pointer="/generated-boundary")
    data["evidence"].append(evidence)
    link = next(row for row in data["fact_evidence"] if row["fact_id"] == claim)
    link["evidence_id"] = evidence["id"]
    return data


class EvidenceSegmentBoundary(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "generated.json"
        self.database = Path(temp.name) / "release.sqlite"

    def run_tool(self, tool, *args, **kwargs):
        return subprocess.run([sys.executable, "-B", str(HERE / tool), *map(str, args)],
                              capture_output=True, text=True, **kwargs)

    def build(self, claim, segment, start, end):
        self.source.write_text(json.dumps(boundary_fixture(claim, segment, start, end)),
                               encoding="utf-8")
        return self.run_tool("tftdb.py", "build", self.source, self.database)

    def assert_returned_claim(self, pov, claim, at):
        request = {"name":"state_at", "arguments":{"at_ms":at}}
        run = self.run_tool("agent_query.py", "--db", self.database, "--game", "game-A",
                            "--pov", pov, "--cutoff", at, input=json.dumps(request))
        self.assertEqual(run.returncode, 0, run.stderr)
        claims = {r["id"]:r["value"] for field in json.loads(run.stdout)["result"]["fields"]
                  for r in field["claims"]}
        self.assertEqual(claims[claim], 73)

    def test_point_at_previous_segment_end_rejected_before_publication(self):
        run = self.build("gold-review", "sa", 250, 250)
        self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
        self.assertEqual(run.stdout, "")
        self.assertEqual(json.loads(run.stderr)["error"], "evidence outside source segment")
        self.assertFalse(self.database.exists())

    def test_last_point_inside_previous_segment_still_queryable(self):
        run = self.build("gold-review", "sa", 249, 249)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assert_returned_claim("pA", "gold-review", 249)

    def test_first_point_of_next_segment_queryable_by_its_pov(self):
        run = self.build("gold-b", "sb", 250, 250)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assert_returned_claim("pB", "gold-b", 250)

    def test_nonempty_span_can_end_at_exclusive_segment_end(self):
        run = self.build("gold-review", "sa", 249, 250)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assert_returned_claim("pA", "gold-review", 250)


if __name__ == "__main__":
    unittest.main()
