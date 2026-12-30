from unittest import TestCase,main
from cascade import expand
class Test(TestCase):
    def test_no_scene(self):
        self.assertEqual(([],False),expand([],lambda:1/0))
    def test_busy(self):
        b=[[0,0,4,4]]*3;self.assertEqual((b,False),expand(b,lambda:1/0,scene_verified_board=True))
    def test_cap_and_duplicate(self):
        base=[[0,0,10,10]];rails=[[0,0,10,10],[0,0,0,2]]+[[i,0,i+5,5] for i in [20,40,60,80,100,120]]
        out,called=expand(base,lambda:rails,scene_verified_board=True);self.assertTrue(called);self.assertEqual(len(out),5);self.assertEqual(len(base),1)
    def test_finite(self):
        out,_=expand([],lambda:[[0,0,float('nan'),9]],scene_verified_board=True);self.assertEqual(out,[])
if __name__=='__main__':main()
