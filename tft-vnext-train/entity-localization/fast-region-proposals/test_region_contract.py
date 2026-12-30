import unittest
import numpy as np
from PIL import Image
from frame_candidates import mapping_hints
from proposals import proposals,ious
from item_shapes import item_shapes
class RegionTests(unittest.TestCase):
    def test_mapper(self):
        r=mapping_hints([[1,2,7,12]],[20,20],'a'*64)['candidates'][0]
        self.assertEqual(r['point_xy_px'],[4.,11.]);self.assertEqual(r['anchor_kind'],'bbox_bottom_center')
        self.assertFalse(r['foot_contact_observed']);self.assertIsNone(r['cell']);self.assertIsNone(r['unit_id'])
    def test_clips(self):
        r=mapping_hints([[0,2,6,10]],[20,20],'a'*64)['candidates'][0];self.assertTrue(r['edge_clipped'])
    def test_rejects_invalid(self):
        for b in ([2,3,1,8],[-1,0,2,3],[1,1,float('nan'),5],[0,0,99,99]):
            with self.assertRaises(ValueError):mapping_hints([b],[8,8],'0'*64)
        with self.assertRaises(ValueError):mapping_hints([], [8,8],'not a source')
    def test_zero_and_small(self):
        im=Image.new('RGB',(16,16))
        self.assertEqual(proposals(im),[]);self.assertEqual(item_shapes(im),[])
        for fn in (proposals,item_shapes):
            self.assertEqual(fn(im,0),[])
            with self.assertRaises(ValueError):fn(im,-1)
    def test_no_identity(self):
        im=Image.fromarray(np.random.default_rng(4).integers(0,256,(120,240,3),np.uint8))
        for row in proposals(im,3):
            self.assertIsNone(row['identity']);self.assertIsNone(row['cell'])
        for row in item_shapes(im,3):
            self.assertIsNone(row['holder_id']);self.assertIsNone(row['equipped'])
    def test_geometry_iou(self):
        np.testing.assert_allclose(ious([0,0,2,2],[[2,0,4,2],[0,0,2,2]]),[0,1],atol=1e-10)
if __name__=='__main__':unittest.main()
