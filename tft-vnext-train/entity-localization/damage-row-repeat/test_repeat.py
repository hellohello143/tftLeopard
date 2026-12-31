from unittest import TestCase,main
from PIL import Image,ImageDraw
from repeat_rows import locate
class Test(TestCase):
 def test_unknown(self):self.assertEqual(locate(Image.new('RGB',(1280,720),'black')),[])
 def test_blank_explicit(self):self.assertEqual(locate(Image.new('RGB',(1280,720),'black'),scene='damage_panel_visible',viewport=[0,0,1280,720]),[])
 def test_noninteger(self):self.assertEqual(locate(Image.new('RGB',(1600,900),'black'),scene='damage_panel_visible',viewport=[0,0,1600,900]),[])
 def test_generated_repeated_icon_text_without_bars(self):
    im=Image.new('RGB',(1280,720),(10,22,25));d=ImageDraw.Draw(im)
    for y in [218,250,282,314,346]:
        d.rectangle((1169,y,1193,y+24),fill=(155,100,45),outline='white')
        d.line((1170,y+3,1190,y+20),fill=(230,30,70),width=2)
        for x in range(1198,1237,6):d.rectangle((x,y+2,x+2,y+10),fill='white')
    a=locate(im,scene='damage_panel_visible',viewport=[0,0,1280,720]);self.assertGreaterEqual(len(a),3)
    self.assertTrue(all(q['owner'] is None and q['numeric_damage'] is None and q['canonical_unit_id'] is None for q in a))
if __name__=='__main__':main()
