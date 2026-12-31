import io,unittest
from PIL import Image,ImageDraw
from approximate import run
def b(im):s=io.BytesIO();im.save(s,format='PNG');return s.getvalue()
class Test(unittest.TestCase):
 def test_invalid_rect(self):
    with self.assertRaises(ValueError):run(b(Image.new('RGB',(640,360),'gray')),[0,0,641,360])
 def test_approximate_not_verified(self):
    im=Image.new('RGB',(1280,720),'gray');d=ImageDraw.Draw(im);d.rectangle([415,320,448,322],fill=(0,245,60));q=run(b(im),[30,127,906,621]);self.assertFalse(q['viewport_verified']);self.assertFalse(q['state_write']);self.assertTrue(all(v['occupancy']=='unknown' and v['cell'] is None and v['unit_id'] is None for v in q['candidates']))
if __name__=='__main__':unittest.main()
