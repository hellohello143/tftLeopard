"""Generated-only parity checks for the streaming catalog JSONL reader."""
import json
import tempfile
import unittest
from pathlib import Path
from agent_catalog import _jsonl

class StreamingCatalogTests(unittest.TestCase):
    def test_splitlines_compatibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"mixed.jsonl"
            p.write_bytes(' {"id":1}\r\n\n {"id":2}\u2028 {"id":3,"text":"é"}\r{"id":4}'.encode())
            old=[json.loads(line) for line in p.read_text().splitlines() if line.strip()]
            self.assertEqual(list(_jsonl(p)),old)
            self.assertEqual([x["id"] for x in old],[1,2,3,4])
    def test_yields_before_parsing_later_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.jsonl"
            p.write_text('{"id":1}\n{invalid}\n')
            rows=_jsonl(p)
            try:
                self.assertEqual(next(rows),{"id":1})
                with self.assertRaises(json.JSONDecodeError):
                    next(rows)
            finally:
                rows.close()

if __name__=="__main__":
    unittest.main()
