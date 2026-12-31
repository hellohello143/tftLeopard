"""Regression tests for source-bound evidence, using only generated inputs."""
import importlib.util
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import still_store
from pathlib import Path

from still_contract import validate, schema, ddl
from still_store import read_db, build, counters, evidence, export, scope_guard
HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("atlas_still_fixture", HERE / "make_fixture.py")
_fixture = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fixture)
make = _fixture.make

class StillEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data = make()

    def test_schema_artifacts(self):
        self.assertEqual(schema(), json.loads((HERE / "still-release.schema.json").read_text()))
        self.assertEqual(ddl(), (HERE / "still-schema.sql").read_text())
        self.assertEqual(self.data, json.loads((HERE / "generated-fixture.json").read_text()))

    def test_sealed_database_roundtrip_and_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "release.sqlite"
            build(self.data, db)
            self.assertEqual(read_db(db), self.data)
            self.assertEqual(counters(read_db(db))["known_machine_facts"], 0)
            for claim in self.data["claims"]:
                proof = evidence(self.data, claim["id"])
                self.assertEqual(proof["claim"], claim)
                self.assertEqual(proof["still"]["id"], claim["still_id"])
            with sqlite3.connect(db) as conn:
                with self.assertRaises(sqlite3.IntegrityError):
                    conn.execute("DELETE FROM claims")
            with self.assertRaises(ValueError):
                build(self.data, db)

    def test_jsonl_export_preserves_claims(self):
        with tempfile.TemporaryDirectory() as directory:
            result = Path(directory) / "claims.jsonl"
            export(self.data, result, table="claims")
            self.assertEqual([json.loads(line) for line in result.read_text().splitlines()], self.data["claims"])

    def test_numeric_score_representations_roundtrip(self):
        candidates = self.data["candidates"]
        self.assertGreaterEqual(len(candidates), 3)
        for row, score in zip(candidates, (1, 1.0, -0.0)):
            row.update(score_kind="raw_score", raw_score=score)
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "scores.sqlite"
            build(self.data, db)
            result = read_db(db)
            self.assertEqual(still_store.canon(result), still_store.canon(self.data))

    def test_large_integral_score_preserves_exact_json(self):
        self.data["candidates"][0].update(score_kind="raw_score", raw_score=2**65 + 1)
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "large.sqlite"
            build(self.data, db)
            self.assertEqual(read_db(db), self.data)

    def test_legacy_integer_scores_recovered_only_with_matching_digest(self):
        row = self.data["candidates"][0]
        row.update(score_kind="raw_score", raw_score=1)
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "legacy.sqlite"
            build(self.data, db)
            with sqlite3.connect(db) as conn:
                conn.execute("DROP TRIGGER sealed_release_meta_delete")
                conn.execute("DELETE FROM release_meta WHERE key='raw_score_representations'")
            self.assertEqual(still_store.canon(read_db(db)), still_store.canon(self.data))

    def test_default_export_validates_once(self):
        with tempfile.TemporaryDirectory() as directory:
            result = Path(directory) / "evidence.jsonl"
            expected = [evidence(self.data, c["id"]) for c in self.data["claims"]]
            with patch.object(still_store, "validate", wraps=validate) as check:
                export(self.data, result)
            self.assertEqual(check.call_count, 1)
            self.assertEqual([json.loads(line) for line in result.read_text().splitlines()], expected)

    def test_private_data_requires_opt_in(self):
        private = {"scope": "private_diagnostic_only"}
        with self.assertRaises(ValueError):
            scope_guard(private, False)
        scope_guard(private, True)

    def test_machine_prediction_cannot_be_known(self):
        claim = next(x for x in self.data["claims"] if x["origin"]=="machine_prediction")
        claim.update(status="known", value=42)
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_uncalibrated_score_cannot_be_probability(self):
        self.data["candidates"][0]["probability"] = .95
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_geometry_cannot_establish_identity(self):
        claim = next(x for x in self.data["claims"] if x["field"]=="unit.identity" and x["origin"]=="manual_label")
        claim.update(status="known", value="faux-unit-a", basis="reviewed_geometry")
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_dangling_source_rejected(self):
        self.data["stills"][0]["source_id"] = "source_nonexistent"
        with self.assertRaises(ValueError):
            validate(self.data)

if __name__ == "__main__":
    unittest.main()
