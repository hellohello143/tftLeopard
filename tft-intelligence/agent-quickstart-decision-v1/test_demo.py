import json
from pathlib import Path
import shutil
import tempfile
import unittest

import demo

class Demo(unittest.TestCase):
    def test_actual_generated_chain(self):
        self.assertEqual(demo.run(), json.loads((demo.HERE/"GENERATED-DEMO.json").read_text()))

    def test_changed_dependency_fails_before_execution(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            shutil.copytree(demo.ROOT/demo.SCHEMA, root/demo.SCHEMA)
            p = root/demo.SCHEMA/"agent_query.py"
            p.write_bytes(p.read_bytes()+b"\n# tampered\n")
            with self.assertRaisesRegex(ValueError, "dependency pin mismatch"):
                demo.run(root)

    def test_symlink_dependency_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            shutil.copytree(demo.ROOT/demo.SCHEMA, root/demo.SCHEMA)
            p = root/demo.SCHEMA/"agent_query.py"
            p.unlink()
            p.symlink_to(demo.ROOT/demo.SCHEMA/"agent_query.py")
            with self.assertRaisesRegex(ValueError, "symlinked dependency"):
                demo.run(root)
