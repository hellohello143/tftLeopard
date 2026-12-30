from unittest import TestCase,main
from transfer import match
class Test(TestCase):
 def test_duplicate_no_double_count(self):self.assertEqual(len(match([[0,0,10,10],[0,0,10,10]],[[0,0,10,10]])),1)
 def test_miss(self):self.assertEqual(match([[0,0,10,10]],[[20,20,30,30]]),[])
 def test_one_to_one(self):self.assertEqual(len(match([[0,0,10,10],[20,20,30,30]],[[0,0,10,10],[20,20,30,30]])),2)
if __name__=='__main__':main()
