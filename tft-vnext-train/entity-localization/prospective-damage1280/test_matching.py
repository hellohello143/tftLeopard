from unittest import TestCase,main
from evaluate import match
class Test(TestCase):
 def test_duplicate(self):self.assertEqual(len(match([[0,0,10,10]]*2,[[0,0,10,10]])),1)
 def test_miss(self):self.assertEqual(match([[0,0,4,4]],[[8,8,12,12]]),[])
if __name__=='__main__':main()
