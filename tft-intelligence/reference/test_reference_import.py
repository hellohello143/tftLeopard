"""Exercise the reference JSONL loader on generated inputs only."""
import json
import sqlite3
import tempfile
import sys
from unittest.mock import patch
import build_reference_db
import unittest
from pathlib import Path
from build_reference_db import load


class ReferenceImport(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"rows.jsonl"
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute('create table rows(a text primary key,b integer,c text not null)')

    def test_key_orders_null_and_file_order(self):
        self.path.write_text('{"b":4,"a":"first","c":"text"}\n{"a":"second","c":"text2","b":null}\n')
        load(self.db,"rows",self.path)
        self.assertEqual(self.db.execute('select * from rows order by rowid').fetchall(),
                         [('first',4,'text'),('second',None,'text2')])

    def test_malformed_row_refusal_and_transaction_rollback(self):
        for bad in ('{"a":"bad","b":1}', '{"a":"bad","b":1,"c":"x","d":0}',
                    '["a","b","c"]', 'null', '{'):
            with self.subTest(bad=bad):
                self.path.write_text('{"a":"first","b":4,"c":"text"}\n'+bad+'\n')
                with self.assertRaises(ValueError) as exc:
                    with self.db: load(self.db,"rows",self.path)
                if bad!='{':
                    self.assertIn(f"{self.path}:2: column mismatch",str(exc.exception))
                self.assertEqual(self.db.execute('select count(*) from rows').fetchone(),(0,))

    def test_sql_constraints_and_empty(self):
        self.path.write_text('')
        load(self.db,"rows",self.path)
        self.assertEqual(self.db.execute('select count(*) from rows').fetchone(),(0,))
        self.path.write_text('{"a":"x","b":1,"c":null}\n')
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db: load(self.db,"rows",self.path)
        self.assertEqual(self.db.execute('select count(*) from rows').fetchone(),(0,))

    def test_full_builder_failure_preserves_output_and_cleans_temp(self):
        root=Path(self.tmp.name)
        image=root/"rf100"/"images.jsonl"
        image.parent.mkdir()
        image.write_text('{"unexpected":"column"}\n')
        output=root/"old.sqlite"
        output.write_bytes(b"old output sentinel")
        for args,target in (([],output),(["--casefold-indexes"],root/"new.sqlite")):
            before=set(root.iterdir())
            with patch.object(build_reference_db,"ROOT",root), patch.object(
                    sys,"argv",["build_reference_db","--out",str(target)]+args):
                with self.assertRaisesRegex(ValueError,"column mismatch"):
                    build_reference_db.main()
            self.assertEqual(set(root.iterdir()),before)
            self.assertEqual(output.read_bytes(),b"old output sentinel")
            if args:self.assertFalse(target.exists())


if __name__=="__main__":
    unittest.main()
