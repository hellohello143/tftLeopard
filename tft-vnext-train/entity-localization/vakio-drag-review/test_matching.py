from unittest import TestCase,main
from evaluate_vakio import pair
class Test(TestCase):
 def test_unique(self):self.assertEqual(len(pair([[0,0,8,8]]*2,[[0,0,8,8]])),1)
 def test_miss(self):self.assertEqual(pair([[0,0,6,6]],[[12,14,20,20]]),[])
if __name__=='__main__':main()
