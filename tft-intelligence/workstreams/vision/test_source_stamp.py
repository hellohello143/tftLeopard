from fractions import Fraction
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import vision

class SourceStamp(unittest.TestCase):
    def test_changed_source_has_no_final_cli_output(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/'clip.mp4'; src.write_bytes(b'generated source sentinel')
            out=Path(td)/'out.jsonl'
            def samples(path, interval):
                yield 0,Fraction(1,30),Image.new('RGB',(12,8))
                replacement=path.with_name('replacement')
                replacement.write_bytes(path.read_bytes())
                replacement.replace(path)
            with patch.object(sys,'argv',['vision',str(src),'--out',str(out)]),patch.object(vision,'samples',samples):
                with self.assertRaisesRegex(ValueError,'Source video changed during decoding'):
                    vision.main()
            self.assertFalse(out.exists())
            self.assertTrue(out.with_name('out.jsonl.partial').is_file())
