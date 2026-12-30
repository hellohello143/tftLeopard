import unittest
from PIL import Image
from small_frame import body_candidates
class Tests(unittest.TestCase):
    def test_half_open(self):
        def d(a):
            self.assertEqual(a.shape[:2],(720,1280));return [dict(estimated_body_xyxy=[20,40,72,108])]
        self.assertEqual(body_candidates(Image.new('RGB',(640,360)),d,normalize=True),[[10,20,36,54]])
    def test_full_stays(self):
        def d(a):self.assertEqual(a.shape[:2],(720,1280));return []
        self.assertEqual(body_candidates(Image.new('RGB',(1280,720)),d,normalize=True),[])
    def test_disabled(self):
        def d(a):self.assertEqual(a.shape[:2],(360,640));return []
        self.assertEqual(body_candidates(Image.new('RGB',(640,360)),d),[])
if __name__=='__main__':unittest.main()
