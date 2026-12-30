from unittest import TestCase,main
from score import assignments,containment
class Tests(TestCase):
    def test_unique(self):self.assertEqual(len(assignments([[0,0,6,6]]*2,[[0,0,6,6]])),1)
    def test_outside(self):self.assertEqual(containment([0,0,5,5],[10,10,12,12]),0)
    def test_coverage(self):self.assertEqual(containment([0,0,4,10],[0,0,8,10]),.5)
if __name__=='__main__':main()
