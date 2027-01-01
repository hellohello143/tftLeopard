import contextlib
import io
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

import agent_catalog


class CatalogJSONTest(unittest.TestCase):
    def test_nonfinite_build_keeps_existing_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "catalog.sqlite"
            target.write_bytes(b"old catalog")
            for invalid in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(invalid=invalid), patch.object(
                    agent_catalog, "records",
                    return_value=[("field", "k", "scope", "source", {"nested":[invalid]})]
                ), self.assertRaises(ValueError):
                    agent_catalog.build(target)
                self.assertEqual(target.read_bytes(), b"old catalog")
                self.assertEqual(list(Path(tmp).iterdir()), [target])

    def test_get_rejects_legacy_invalid_json_and_preserves_normal_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "catalog.sqlite"
            with contextlib.closing(sqlite3.connect(target)) as db:
                db.execute("CREATE TABLE records(corpus,key,scope,path,payload)")
                for key, payload in (("good",'{"n":[1.5]}'), ("bad",'{"n":[1e309]}')):
                    db.execute("INSERT INTO records VALUES('field',?,'scope','src',?)", (key,payload))
                db.commit()
            def invoke(key, out, err):
                with patch.object(sys,"argv",["agent_catalog.py","--db",str(target),"get","field",key]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    agent_catalog.main()
            out, err = io.StringIO(), io.StringIO()
            invoke("good", out, err)
            self.assertEqual(json.loads(out.getvalue()), {"corpus":"field","key":"good","scope":"scope","source_path":"src","record":{"n":[1.5]}})
            out, err = io.StringIO(), io.StringIO()
            with self.assertRaises(SystemExit) as caught:
                invoke("bad", out, err)
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("Catalog contains invalid JSON",err.getvalue())
