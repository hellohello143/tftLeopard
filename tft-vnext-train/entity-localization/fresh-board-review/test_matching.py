from unittest import TestCase,main
from verify import match
class Test(TestCase):
    def test_duplicate(self):self.assertEqual(len(match([[1,1,7,9],[1,1,7,9]],[[1,1,7,9]])),1)
    def test_empty(self):self.assertEqual(match([],[[1,1,7,9]]),[])
    def test_different(self):self.assertEqual(match([[1,1,7,9]],[[12,10,17,19]]),[])
if __name__=='__main__':main()
