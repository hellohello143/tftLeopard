import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import vision

class DecodePublication(unittest.TestCase):
    def test_existing_file_racing_publication_survives(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'results.jsonl'
            tmp=out.with_name(out.name+'.partial')
            oldrename=Path.rename
            oldlink=os.link
            def race_rename(src,dst):
                Path(dst).write_bytes(b'competitor')
                return oldrename(src,dst)
            def race_link(src,dst):
                Path(dst).write_bytes(b'competitor')
                return oldlink(src,dst)
            with patch.object(sys,'argv',['vision.py','unused.mkv','--out',str(out)]), \
                 patch.object(vision,'decode',return_value=iter([{'fixture':1}])), \
                 patch.object(Path,'rename',race_rename),patch.object(os,'link',race_link), \
                 contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError,'Output exists'):
                    vision.main()
            self.assertEqual(out.read_bytes(),b'competitor')
            self.assertEqual(tmp.read_bytes(),b'{"fixture":1}\n')
    def test_dangling_symlink_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'results.jsonl'
            target=Path(td)/'absent'
            out.symlink_to(target)
            with patch.object(sys,'argv',['vision.py','unused.mkv','--out',str(out)]), \
                 patch.object(vision,'decode',return_value=iter([{'fixture':1}])), \
                 contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError,'Output exists'):
                    vision.main()
            self.assertTrue(out.is_symlink())
            self.assertFalse(target.exists())
