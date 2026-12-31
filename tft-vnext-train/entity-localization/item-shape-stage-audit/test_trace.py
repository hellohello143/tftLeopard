import unittest
import numpy as np
from PIL import Image,ImageDraw
from trace_item import trace,scalar_projection,project_array
from item_shapes import item_shapes
from audit import assess
class Tests(unittest.TestCase):
    def test_project(self):
        a=[[4,8,12,16],[100,100,116,116]]
        self.assertEqual(project_array(a,1280,720,704,396).tolist(),[scalar_projection(b,1280,720,704,396) for b in a])
    def test_generated_parity(self):
        im=Image.fromarray(np.random.default_rng(17).integers(0,256,(360,640,3),dtype=np.uint8));d=ImageDraw.Draw(im);d.rectangle((120,100,132,112),fill='#98afda',outline='#ff9933')
        out,s=trace(im)
        for c in (16,32,64,128):self.assertEqual(out[:c],item_shapes(im,c))
        self.assertGreater(len(s['full_raster_geometry']),len(s['dense_roi_geometry']))
    def test_match_oracle(self):
        a=[[0,0,10,10]];b=[a[0],a[0]]
        self.assertEqual(assess(a,b)[0],1);self.assertTrue(assess(a,b)[1].all());self.assertEqual(assess([],b)[0],0)
if __name__=='__main__':unittest.main()
