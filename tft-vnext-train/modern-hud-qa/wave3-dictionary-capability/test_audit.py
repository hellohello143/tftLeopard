import unittest
from audit import fields,ctc_vocab,segmentable,tesseract_lexical,script_inventory
class Test(unittest.TestCase):
    def test_exact_unicode_no_transliteration(self):
        self.assertFalse(segmentable('한',['','h','a','n',' ']))
        self.assertTrue(segmentable('한',['','한',' ']))
        self.assertFalse(segmentable('e\u0301',['é']))
    def test_token_segmentation(self):
        self.assertTrue(segmentable('abab',['','ab']))
        self.assertFalse(segmentable('aba',['','ab']))
        self.assertTrue(segmentable('A B',['A',' ','B']))
    def test_vocab_indices(self):
        self.assertEqual(ctc_vocab(['x','1'],4),['','x','1',' '])
        for x,n in [(['','x'],4),(['a','a'],4),([' '],3),(['a'],4)]:
            with self.assertRaises(ValueError):ctc_vocab(x,n)
    def test_text_spacing_scope(self):
        self.assertTrue(tesseract_lexical('A B',['A','B']))
        self.assertFalse(tesseract_lexical('A あ',['A']))
    def test_wire_field_bounds(self):
        self.assertEqual(list(fields(memoryview(bytes([8,150,1,18,2,65,66])))),[(1,0,150),(2,2,memoryview(b'AB'))])
        for x in [b'\x12\x07x',b'\x80',b'\x00']:
            with self.assertRaises(ValueError):list(fields(memoryview(x)))
    def test_script_inventory_distinct(self):
        self.assertEqual(script_inventory(['한','ก','A'])['tokens_with_hangul'],1)
        self.assertEqual(script_inventory(['한','ก','A'])['tokens_with_thai'],1)
