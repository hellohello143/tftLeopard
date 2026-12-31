import unittest
from PIL import Image,ImageDraw
from rows import runs,proposals,merged
class Tests(unittest.TestCase):
 def test_runs(self):self.assertEqual(runs([0,1,4,5,8]),[[0,1],[4,5],[8]])
 def test_known_geometry(self):
    im=Image.new('RGB',(640,360),(20,25,30));d=ImageDraw.Draw(im)
    for r in ((106,304,110,308),(113,304,117,308),(120,304,122,308)):
      d.rectangle(r,fill=(235,235,235))
    q=proposals(im,(100,310));self.assertGreaterEqual(len(q),1);self.assertLessEqual(len(q),3)
    self.assertTrue(any(f[0]<=106 and f[2]>=123 and f[1]<=304 and f[3]>=309 and n[0]<=120 and n[2]>=123 for n,f in q))
 def test_no_high_support(self):
    im=Image.new('RGB',(640,360),(90,90,90));self.assertEqual(proposals(im,(100,310)),[])
 def test_outside_region(self):
    im=Image.new('RGB',(640,360));d=ImageDraw.Draw(im);d.rectangle((2,2,10,10),fill=(255,255,255));self.assertEqual(proposals(im,(100,310)),[])
 def test_invalid_mode_shape(self):
    self.assertEqual(proposals(Image.new('L',(640,360)),(100,310)),[]);self.assertEqual(proposals(Image.new('RGB',(1280,720)),(100,310)),[])
 def test_dedup(self):
    a=([0,1,2,3],[0,1,4,5]);b=([1,1,2,3],[0,1,4,5]);self.assertEqual(merged([a,a],[a,b]),[a,b])
if __name__=='__main__':unittest.main()
