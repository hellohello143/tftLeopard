from unittest import TestCase
from routing import route
from audit import count,transplant

def candidate(x,y):return {'source_ridge_point':[x,y]}
class Tests(TestCase):
    def test_diversity(self):
        cs=[candidate(100,50),candidate(101,51),candidate(350,200),candidate(400,220)]
        self.assertEqual(route(cs,(640,360),2),[cs[0],cs[2]])
        self.assertEqual(len(cs),4)
    def test_passthrough_and_validation(self):
        self.assertEqual(route([],(640,360),4),[])
        with self.assertRaises(ValueError):route([],(0,360),4)
        with self.assertRaises(ValueError):route([],(640,360),True)
    def test_oracle(self):
        a=[0,0,10,10];b=[10,10,20,20];c=[-5,-5,15,15]
        self.assertEqual(count([a],[b]),0);self.assertEqual(count([a],[b],'size'),0);self.assertEqual(count([a],[b],'center'),1)
        self.assertEqual(count([a],[c],'size'),1);self.assertEqual(count([a],[c],'center'),0)
        self.assertEqual(count([a],[a,a],'center'),1)
    def test_assignment(self):
        self.assertEqual(count([[0,0,10,10],[2,0,12,10]],[[1,0,11,10],[-2,0,8,10]]),2)
