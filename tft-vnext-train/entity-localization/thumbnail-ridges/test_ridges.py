import unittest
from PIL import Image,ImageDraw
from ridges import locate
class Tests(unittest.TestCase):
    def test_empty(self):self.assertEqual(locate(Image.new('RGB',(640,360),'grey')),[])
    def test_size(self):self.assertEqual(locate(Image.new('RGB',(1280,720),'grey')),[])
    def test_single_green_rail(self):
        im=Image.new('RGB',(640,360),(135,109,113));d=ImageDraw.Draw(im);d.rectangle([290,139,315,143],fill=(20,25,22));d.rectangle([291,140,313,141],fill=(29,196,37));d.ellipse([294,145,317,172],fill=(105,72,57))
        q=locate(im);self.assertTrue(any(abs(v['source_ridge_point'][0]-302)<6 and abs(v['source_ridge_point'][1]-140)<3 for v in q));self.assertTrue(all(v['holder'] is None and v['identity'] is None and v['cell'] is None for v in q))
    def test_cap(self):self.assertEqual(locate(Image.new('RGB',(640,360),'grey'),0),[])
if __name__=='__main__':unittest.main()
