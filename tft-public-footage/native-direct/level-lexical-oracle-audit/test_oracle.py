import unittest
from PIL import Image
import evaluate as e
class Fake:
    def __init__(self,views):self.views=iter(views)
    def read(self,img):return next(self.views)
class Tests(unittest.TestCase):
    def test_exact_japanese(self):
        self.assertEqual(e.parse('レベル ５'),('レベル',5));self.assertIsNone(e.parse('レベル 5/9'));self.assertIsNone(e.parse('ランク 5'))
    def test_conflicting_low_score(self):
        r=Fake([('レベル 5',.95),('レベル 5',.92),('レベル 6',.02)])
        self.assertIsNone(e.recognize(r,Image.new('RGB',(18,8)),e.parse))
    def test_unparsed_does_not_vote(self):
        r=Fake([('レベル 5',.95),('レベル 5',.92),('rank 5',.98)])
        self.assertEqual(e.recognize(r,Image.new('RGB',(18,8)),e.parse),('レベル',5))
    def test_no_parse_no_admission(self):
        r=Fake([('5',.99),('5',.99),('5',.99)])
        self.assertIsNone(e.recognize(r,Image.new('RGB',(18,8)),e.parse))
    def test_disagreement_prefix(self):
        r=Fake([('Lvl. 5',.98),('Lvl. 5',.98),('等級 5',.98)])
        self.assertIsNone(e.recognize(r,Image.new('RGB',(18,8)),e.parse))
    def test_containment(self):
        self.assertTrue(e.contains((1,2,9,8),(3,4,8,8)));self.assertFalse(e.contains((1,2,9,8),(3,4,10,8)))
    def test_generated_truth(self):
        for w in e.WORDS.values():
            for f in e.FONTS:
                im,b,d=e.render(w+' 10',f,8,False,True);self.assertEqual(im.size,(640,360));self.assertTrue(e.contains(b,d))
if __name__=='__main__':unittest.main()
