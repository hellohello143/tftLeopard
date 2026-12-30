import unittest,json
from PIL import Image,ImageDraw
from footer import locate
class Test(unittest.TestCase):
    def test_blank(self):self.assertIsNone(locate(Image.new('RGB',(250,150),'black'),[0,0,250,150]))
    def test_generated(self):
        im=Image.new('RGB',(260,150),(7,14,20));d=ImageDraw.Draw(im);d.line((5,105,254,105),fill=(70,85,87),width=2);d.rectangle((5,110,40,143),fill=(100,170,230));d.ellipse((9,113,37,140),fill=(255,90,130))
        for x in range(50,126,7):d.rectangle((x,125,x+3,133),fill='white')
        q=locate(im,[0,0,260,150]);self.assertIsNotNone(q);self.assertIsNone(q['owner']);self.assertIsNone(q['consumable_target']);self.assertFalse(q['state_write']);json.dumps(q)
if __name__=='__main__':unittest.main()
