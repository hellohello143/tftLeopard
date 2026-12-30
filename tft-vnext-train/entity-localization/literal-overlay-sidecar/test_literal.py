import io,hashlib,unittest
from PIL import Image
from literal import run,recognize,locale_hint
class Fake:
 def __init__(self,pairs):self.pairs=iter(pairs)
 def read(self,im):return next(self.pairs)
class Tests(unittest.TestCase):
 def test_exact_nfc(self):
    q=Fake([('Ceinture du ge\u0301ant',.98),('Ceinture du géant',.94)]);self.assertEqual(recognize(Image.new('RGB',(100,20)),q)[0],'Ceinture du géant')
 def test_accents_disagree(self):
    q=Fake([('français',.99),('francais',.99)]);self.assertIsNone(recognize(Image.new('RGB',(100,20)),q)[0])
 def test_no_guess(self):
    q=Fake([('001.25',.99),('001.25',.99)]);self.assertEqual(recognize(Image.new('RGB',(100,20)),q)[0],'001.25')
 def test_source_mismatch(self):self.assertRaises(ValueError,run,b'123',{'source_sha256':'bad'})
 def test_bad_locale(self):self.assertRaises(ValueError,locale_hint,'unknown locale')
 def test_never_admit(self):
    b=io.BytesIO();Image.new('RGB',(100,80),'pink').save(b,format='PNG');raw=b.getvalue();h=hashlib.sha256(raw).hexdigest()
    review=dict(source_sha256=h,frame_size=[100,80],coordinates='source_pixel_xyxy_half_open',state_write=False,canonical_state=None,groups={'card_candidates':[dict(candidate_key=h+':card_candidates:0',name_strip_candidate=[2,2,40,20])]});q=Fake([('Item 6 usos',.96),('Item 6 usos',.94)]);a=run(raw,review,'pt-BR',q)[0]
    self.assertEqual(a['literal_candidate'],'Item 6 usos');self.assertIsNone(a['owner']);self.assertIsNone(a['canonical_id']);self.assertIsNone(a['numeric_value']);self.assertFalse(a['state_write']);self.assertEqual(a['source_sha256'],h);self.assertEqual(len(a['crop_rgb_sha256']),64)
if __name__=='__main__':unittest.main()
