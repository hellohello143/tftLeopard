from unittest import TestCase
from PIL import Image,ImageDraw
from radial import locate,mix
from audit import count

class Tests(TestCase):
    def test_scene_gate(self):
        im=Image.new('RGB',(640,360))
        self.assertFalse(locate(im,8))
        self.assertFalse(locate(im,8,'board_verified'))
        with self.assertRaises(ValueError):locate(im,0,'board_verified')
    def test_circle_center(self):
        im=Image.new('RGB',(640,360));ImageDraw.Draw(im).ellipse((188,108,212,132),fill='#d37faf')
        p=locate(im,4,'board_verified')
        self.assertTrue(p)
        x,y=p[0]['anchor_xy']
        self.assertLessEqual((x-200)**2+(y-120)**2,16)
        self.assertEqual(locate(im,1,'board_verified'),p[:1])
        self.assertIsNone(p[0]['identity'])
        self.assertEqual(p[0]['occupancy'],'unknown')
    def test_mix(self):
        a={'body_xyxy':[0,0,10,10]};b={'body_xyxy':[20,20,30,30]}
        self.assertEqual(mix([a],[a,b],2),[a,b])
    def test_centers(self):
        a=[0,0,10,10];b=[-10,-10,20,20]
        self.assertEqual(count([a],[b]),0);self.assertEqual(count([a],[b],True),1)
        self.assertEqual(count([a],[b,b],True),1)
