from unittest import TestCase,main
from score import match
class Tests(TestCase):
 def test_unique(self):self.assertEqual(len(match([[0,0,5,5]]*2,[[0,0,5,5]])),1)
 def test_unmatched(self):self.assertEqual(match([[0,0,3,3]],[[5,5,9,9]]),[])
if __name__=='__main__':main()
