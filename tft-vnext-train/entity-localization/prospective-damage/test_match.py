from unittest import TestCase,main
from evaluate import pairs
class Tests(TestCase):
 def test_unique(self):self.assertEqual(len(pairs([[0,0,7,7]]*2,[[0,0,7,7]])),1)
 def test_independent_panes(self):
    self.assertEqual(len(pairs([[60,0,80,10]],[[0,0,20,10],[60,0,80,10]])),1)
if __name__=='__main__':main()
