from unittest import TestCase,main
from cohort import bootstrap
class Test(TestCase):
    def test_identical(self):self.assertEqual(bootstrap([[5,1,1],[9,2,2]],rep=100),[0,0])
    def test_known(self):self.assertEqual(bootstrap([[8,1,3],[16,2,6]],rep=100),[.25,.25])
    def test_seed(self):self.assertEqual(bootstrap([[5,1,1],[9,2,4]],seed=91,rep=100),bootstrap([[5,1,1],[9,2,4]],seed=91,rep=100))
if __name__=='__main__':main()
