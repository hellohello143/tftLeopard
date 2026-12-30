import unittest
from stable import project,stable_box
class Stable(unittest.TestCase):
    def test_same_box_for_partial_fill(self):
        self.assertEqual(stable_box([100,100,108,104],(1280,720)),stable_box([100,100,130,104],(1280,720)))
    def test_clipped(self):
        l,t,r,b=stable_box([1250,705,1279,718],(1280,720));self.assertTrue(0<=l<r<=1280 and 0<=t<b<=720)
    def test_invalid(self):
        for m in ([5,1,2,2],[0,0,12,99],[-1,0,3,3]):
            with self.assertRaises(ValueError):stable_box(m,(16,16))
    def test_no_identity_or_occupancy(self):
        m={'marker_xyxy':[12,10,20,13]};rs=project([m],(320,180));self.assertEqual(len(rs),1);self.assertFalse(rs[0]['foot_observed']);self.assertEqual(rs[0]['occupancy'],'unknown');self.assertNotIn('estimated_body_xyxy',m)
if __name__=='__main__':unittest.main()
