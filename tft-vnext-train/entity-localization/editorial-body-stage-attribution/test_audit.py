import unittest
from audit import round_project,assess,full_geometry
class Test(unittest.TestCase):
    def test_projection(self):self.assertEqual(round_project([[0,0,640,360]]).tolist(),[[0,0,1024,576]])
    def test_max_cardinality(self):
        m,e=assess([[0,0,10,10]],[[0,0,10,10],[0,0,10,10]])
        self.assertEqual(m,1);self.assertEqual(e.tolist(),[True,True])
    def test_full_geometry_bounds(self):
        for native in (True,False):
            q=full_geometry(native);self.assertTrue((q[:,:2]>=0).all());self.assertTrue((q[:,2]<=1024).all());self.assertTrue((q[:,3]<=576).all())
if __name__=='__main__':unittest.main()
