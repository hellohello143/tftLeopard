from unittest import TestCase,main
import numpy as np
from refine import propose
class Tests(TestCase):
    def test_blank(self):
        a=np.full((360,640,3),80,np.uint8);self.assertEqual(propose(a,300,110,[287,113,313,143]),[287,113,313,143])
    def test_border(self):
        a=np.zeros((360,640,3),np.uint8);self.assertEqual(propose(a,8,110,[1,112,19,142]),[1,112,19,142])
    def test_edges(self):
        a=np.full((360,640,3),80,np.uint8);a[120:144,290:312]=[190,23,58];b=propose(a,300,110,[287,113,313,143]);self.assertTrue(270<b[0]<b[2]<330 and 108<b[1]<b[3]<160)
if __name__=='__main__':main()
