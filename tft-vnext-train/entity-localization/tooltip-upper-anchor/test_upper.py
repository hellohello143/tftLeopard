from unittest import TestCase,main
from PIL import Image
from upper import locate as upper
from icon_anchor import locate as icon
class Test(TestCase):
    def test_blank(self):
        im=Image.new('RGB',(640,360),'grey');self.assertEqual(upper(im),[]);self.assertEqual(icon(im),[])
    def test_aspect(self):
        im=Image.new('RGB',(640,640));self.assertEqual(upper(im),[]);self.assertEqual(icon(im),[])
if __name__=='__main__':main()
