import contextlib
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import preflight as p
from test_query_v2 import make  # Existing generated-only fixtures.
from query_v2 import CORPORA

BASE = {"grain":"terminal_variant","purpose":"retrospective_local_coverage","fields":["units_raw"]}

class Preflight(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = {k:make(self.root,k) for k in CORPORA}
    def rows(self, **kw):
        return p.plan(self.root, BASE | kw)["candidates"]
    def accepted(self, **kw):
        return [r for r in self.rows(**kw) if r["status"]=="queryable_if_authorized"]
    def test_field_intersection(self):
        self.assertEqual([r["corpus"] for r in self.accepted(fields=["level","augments_raw"])], ["set65_2022"])
        self.assertEqual(self.accepted(fields=["gold_left","augment_fields_raw"]), [])
    def test_patch_evidence_never_relaxes(self):
        for mode, field, expected, flag in (("source_reported","units_raw","set4_2021","--patch"),
                                            ("filename_build","unit_values_raw","ranked2022","--build")):
            row, = self.accepted(fields=[field],patch={"mode":mode,"value":"12.2"})
            self.assertEqual(row["corpus"], expected)
            self.assertIn(flag, row["query_v2_subcommand_argv"])
        self.assertFalse(self.accepted(patch={"mode":"verified_game_patch","value":"12.2"}))
    def test_region_precise(self):
        eligible = self.accepted(region={"mode":"publisher_scope","value":"EUW"})
        self.assertEqual([r["corpus"] for r in eligible], ["set4_2021"])
        self.assertFalse(self.accepted(region={"mode":"publisher_scope","value":"KR"}))
        self.assertFalse(self.accepted(region={"mode":"verified_match_region","value":"EUW"}))
    def test_revision(self):
        self.assertFalse(self.accepted(publisher_revision=999))
    def test_policy(self):
        for grain in ("unique_match","frame","event","unit_instance"):
            self.assertFalse(self.accepted(grain=grain))
        for purpose in ("decision_time","redistribution","model_training"):
            self.assertFalse(self.accepted(purpose=purpose))
    def test_argv_executes_unchanged(self):
        row, = self.accepted(fields=["level"],patch={"mode":"source_reported","value":"10.25"},
                             region={"mode":"publisher_scope","value":"EUW"},limit=3)
        cmd=[sys.executable,str(p.STOCKPILE/"query_v2.py"),"--db",str(self.db[row["corpus"]]),*row["query_v2_subcommand_argv"]]
        out = json.loads(subprocess.check_output(cmd))
        self.assertEqual(out["deterministic_sample_rows"],3)
        self.assertTrue(out["complete_only"])
    def test_no_payloads_locators_or_license_text(self):
        with contextlib.closing(sqlite3.connect(self.db["ranked2020"])) as c:
            c.execute("UPDATE corpora SET license_declared='private://DO_NOT_ECHO'")
            c.execute("UPDATE match_rows SET payload='SECRET_INVALID_PAYLOAD'")
            c.commit()
        raw = json.dumps(self.rows())
        for forbidden in ("DO_NOT_ECHO","PRIVATE_FILE","SECRET_INVALID_PAYLOAD",str(self.root)):
            self.assertNotIn(forbidden,raw)
        self.assertIn("queryable_if_authorized", raw)
        with contextlib.closing(sqlite3.connect(self.db["ranked2020"])) as c:
            c.set_authorizer(p.allow_metadata)
            for sql in ("SELECT payload FROM match_rows","SELECT file FROM source_files",
                        "SELECT record_no FROM origins","DELETE FROM corpora","ATTACH ':memory:' AS xx"):
                with self.assertRaises(sqlite3.DatabaseError): c.execute(sql)
    def test_missing_incomplete_damaged_and_views(self):
        self.db["ranked2020"].unlink()
        with contextlib.closing(sqlite3.connect(self.db["ranked2022"])) as c:
            c.execute("DELETE FROM completed_corpora");c.commit()
        with contextlib.closing(sqlite3.connect(self.db["set65_2022"])) as c:
            c.execute("UPDATE corpora SET sha256='private://do-not-echo'");c.commit()
        with contextlib.closing(sqlite3.connect(self.db["set4_2021"])) as c:
            c.execute("DROP TABLE match_rows")
            c.execute("CREATE VIEW match_rows AS SELECT * FROM origins");c.commit()
        self.assertEqual(self.accepted(), [])
        self.assertEqual({r["reasons"][0] for r in self.rows()},
            {"local_export_missing","missing_incomplete_or_ambiguous_metadata","invalid_metadata","invalid_export_schema"})
    def test_input_validation(self):
        for bad in ({"fields":["sql"]}, {"fields":["level","level"]},{"fields":[]}, {"complete_only":"true"},
                    {"limit":True},{"publisher_revision":False},{"limit":50001},{"secret":"redacted"},
                    {"patch":{"mode":"filename_build","value":"--inject"}}):
            with self.assertRaises(ValueError): self.rows(**bad)
        for blob in (b'{"grain":"x","grain":"y"}',b' '*8193):
            with self.assertRaises(ValueError): p.read_request(io.BytesIO(blob))
if __name__=="__main__": unittest.main()
