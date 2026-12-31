import unittest
import numpy as np
from size_only import adjust,box_for_side,score_edges
class Contract(unittest.TestCase):
 def test_center_parity(self):
    b=[7,8,14,16];q=box_for_side(b,12,100,100)
    self.assertEqual((q[0]+q[2],q[1]+q[3]),(21,24))
 def test_panel_center_untouched(self):
    q=[8,8,16,16];a=np.zeros((50,50,3),dtype=np.uint8)
    self.assertEqual(adjust(a,[q],[12,14],12,[0,0,30,30],'directional'),[q])
 def test_border_never_clipped(self):
    b=[0,0,5,5];a=np.zeros((50,50,3),dtype=np.uint8)
    self.assertEqual(adjust(a,[b],[12],12,method='median'),[b])
 def test_edge_response_to_square(self):
    a=np.zeros((50,50,3),dtype=np.uint8);a[18:32,18:32]=255
    b=[20,20,30,30]
    self.assertEqual(adjust(a,[b],[10,14,18],14,method='directional'),[[18,18,32,32]])
