import unittest
import numpy as np
from PIL import Image
from grouping import group_candidates,center_key,row,kept,pool
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('center_group_audit',Path(__file__).resolve().parent/'audit.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
as_groups,groups_match,statistics=module.as_groups,module.groups_match,module.statistics
from item_shapes import item_shapes
class Test(unittest.TestCase):
    def test_exact_center_not_overlap(self):
        c=[(10.,[0,0,12,12]),(9.,[2,2,10,10]),(8.,[1,0,13,12]),(7.,[20,20,28,28])]
        g=group_candidates(c,(704,396),'a'*64,4)
        self.assertEqual(len(g),2);self.assertEqual(len(g[0]['alternatives']),2)
        self.assertEqual(g[0]['native_anchor'],[6,6]);self.assertEqual(g[1]['native_anchor'],[24,24])
        self.assertEqual(g[0]['source_sha256'],'a'*64)
    def test_one_group_one_ref(self):
        g=[dict(native_anchor=[5,5],alternatives=[{'source_item_like_xyxy':[0,0,10,10]},{'source_item_like_xyxy':[1,1,9,9]}])]
        self.assertEqual(groups_match(g,[[0,0,10,10],[1,1,9,9]])[0],1)
        self.assertEqual(statistics(g,[[0,0,10,10]])['box_hypotheses'],2)
    def test_source_and_budget(self):
        with self.assertRaises(ValueError):group_candidates([], (704,396),'bad',1)
        with self.assertRaises(ValueError):group_candidates([], (704,396),'a'*64,65)
    def test_frozen_parity(self):
        im=Image.fromarray(np.random.default_rng(22).integers(0,256,(360,640,3),dtype=np.uint8));c=pool(im);q=kept(c)
        for cap in (16,32,64,128):self.assertEqual([row(z,im.size) for z in q[:cap]],item_shapes(im,cap))
        g=group_candidates(c,im.size,'a'*64,64)
        self.assertLessEqual(sum(len(x['alternatives']) for x in g),128)
        self.assertEqual(len(g),len({tuple(x['normalized_anchor']) for x in g}))
if __name__=='__main__':unittest.main()
