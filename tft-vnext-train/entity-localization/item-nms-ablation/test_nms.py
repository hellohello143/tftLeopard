import unittest
import numpy as np
from PIL import Image
from ablation import pool,suppress,locate_alt
from item_shapes import item_shapes
from audit import overlap_counts
class Tests(unittest.TestCase):
    def test_baseline_and_prefix(self):
        im=Image.fromarray(np.random.default_rng(27).integers(0,256,(360,640,3),dtype=np.uint8));p=pool(im)
        q=suppress(p,im.size,None,False);r=suppress(p,im.size,None,True)
        for c in (16,32,64,128):
            self.assertEqual(q[:c],item_shapes(im,c));self.assertEqual(r[:c],suppress(p,im.size,c,True))
    def test_overlap_threshold_and_duplicate(self):
        p=[(10.,[10,10,20,20]),(9.,[14,10,24,20]),(8.,[10,10,20,20])]
        self.assertEqual(len(suppress(p,(704,396),16,False)),1)
        self.assertEqual(len(suppress(p,(704,396),16,True)),2)
        o=overlap_counts([q['source_item_like_xyxy'] for q in suppress(p,(704,396),16,True)])
        self.assertEqual(o['pairs_iou_gt20'],1);self.assertEqual(o['pairs_iou_gt50'],0);self.assertEqual(o['exact_duplicate_pairs'],0)
    def test_small_and_zero_cap(self):
        im=Image.new('RGB',(50,50));self.assertEqual(locate_alt(im),[]);self.assertEqual(suppress([],im.size,0,True),[])
if __name__=='__main__':unittest.main()
