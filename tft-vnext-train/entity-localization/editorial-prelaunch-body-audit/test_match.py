import unittest
from audit import match,project
class Tests(unittest.TestCase):
    def test_exact_project(self):
        self.assertEqual(project([0,0,640,360]),[0,0,1024,576])
        self.assertEqual(project([100,50,200,100]),[160,80,320,160])
    def test_one_to_one(self):
        self.assertEqual(match([[0,0,10,10]],[[0,0,10,10],[0,0,10,10]]),1)
        self.assertEqual(match([],[[0,0,10,10]]),0)
    def test_center_is_separate(self):
        self.assertEqual(match([[0,0,10,10]],[[4,4,14,14]]),0)
        self.assertEqual(match([[0,0,10,10]],[[4,4,14,14]],True),1)
if __name__=='__main__':unittest.main()
