import json,unittest
from PIL import Image,ImageDraw,ImageFont
from header import region
class Tests(unittest.TestCase):
    def test_blank(self):self.assertEqual(region(Image.new('RGB',(160,120),'black'),[0,0,160,120]),{'header':None,'footer':None})
    def test_small(self):self.assertEqual(region(Image.new('RGB',(20,20),'white'),[0,0,20,20]),{'header':None,'footer':None})
    def test_generated_title(self):
        im=Image.new('RGB',(260,140),(9,18,20));d=ImageDraw.Draw(im);d.rectangle((5,5,43,43),fill=(62,86,155),outline='yellow',width=2);d.ellipse((10,9,38,38),fill=(205,95,62));d.rectangle((52,18,175,24),fill='white')
        for y in (56,72,85,100):d.rectangle((12,y,180,y+4),fill=(183,183,183))
        a=region(im,[0,0,260,140]);self.assertIsNotNone(a['header']);self.assertIsNone(a['footer']);self.assertIsNone(a['header']['identity']);json.dumps(a)
if __name__=='__main__':unittest.main()
