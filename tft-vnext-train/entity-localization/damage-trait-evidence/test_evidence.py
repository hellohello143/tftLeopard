import unittest
from PIL import Image,ImageDraw
from damage import locate as damage
from tooltips import locate as panels,armory_icons
from evidence import run,line_boxes,strict_text
class Tests(unittest.TestCase):
    def test_blank(self):
        im=Image.new('RGB',(640,360),'grey');r=run(im);self.assertFalse(r['state_write']);self.assertIsNone(r['canonical_state']);self.assertEqual(r['damage_rows'],[]);self.assertEqual(r['tooltip_candidates'],[]);self.assertEqual(r['armory_icon_candidates'],[])
    def test_lines(self):
        im=Image.new('RGB',(150,60),'black');d=ImageDraw.Draw(im);d.rectangle((10,8,100,13),fill='white');d.rectangle((15,25,110,30),fill='white');self.assertEqual(len(line_boxes(im,[0,0,150,60])),2)
    def test_reader_absent(self):self.assertIsNone(strict_text(Image.new('RGB',(50,15)),None))
    def test_aspect(self):
        im=Image.new('RGB',(640,640));self.assertEqual(damage(im),[]);self.assertEqual(panels(im),[]);self.assertEqual(armory_icons(im),[])
if __name__=='__main__':unittest.main()
