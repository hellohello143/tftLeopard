import unittest
from targets import quantization,size_bins,neighbor_bins
class Tests(unittest.TestCase):
    def test_cell_collision(self):
        q=quantization([[0,0,6,6],[2,2,8,8]],8)
        self.assertEqual(q['cells'],1);self.assertEqual(q['collision_excess'],1);self.assertEqual(q['colliding_boxes'],2);self.assertEqual(q['collision_pairs'],1)
        self.assertIsNone(q['offset_max_error'])
    def test_independent_cell(self):
        q=quantization([[0,0,4,4],[12,6,16,10]],4)
        self.assertEqual(q['cells'],2);self.assertAlmostEqual(q['offset_max_error'],0)
    def test_anisotropic_transform(self):
        q=quantization([[0,0,10,10],[9,9,19,19]],16,(2.,1.8))
        self.assertEqual(q['cells'],2);self.assertAlmostEqual(q['offset_max_error'],0)
    def test_bins(self):
        q=[[0,0,15,15],[12,12,30,30],[80,80,112,112]]
        self.assertEqual(size_bins(q),['small_lt16','medium_16_lt24','large_ge24'])
        self.assertEqual(neighbor_bins(q),['near_reviewed_neighbor_le24']*2+['no_near_reviewed_neighbor'])
    def test_invalid(self):
        with self.assertRaises(ValueError):quantization([[0,0,0,3]],4)
        with self.assertRaises(ValueError):quantization([],0)
if __name__=='__main__':unittest.main()
