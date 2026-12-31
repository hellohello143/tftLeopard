import unittest
from trace import classification, contained
class Contract(unittest.TestCase):
    def test_gate_boundary(self):
        self.assertEqual(classification(3,.90,3),"correct_passes_gate")
        self.assertEqual(classification(3,.899,3),"correct_below_gate")
    def test_no_grammar(self):
        self.assertEqual(classification(None,.999,"3-2"),"invalid_grammar")
    def test_plausible_wrong(self):
        self.assertEqual(classification(4,.80,3),"wrong_below_gate")
        self.assertEqual(classification("3",.93,3),"wrong_passes_gate")
    def test_containment(self):
        self.assertTrue(contained([1,1,3,3],[1,1,3,3]))
        self.assertFalse(contained([-1,1,2,3],[0,0,3,4]))
