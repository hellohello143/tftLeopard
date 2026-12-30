import unittest
from PIL import Image,ImageDraw
from auto_shop_geometry import native_xyxy,locate,PriceOCR,BOUND
class Stub(PriceOCR):
 def __init__(self,text):self.text=text;self.called=0
 def read(self,crop):self.called+=1;return self.text
class TestAuto(unittest.TestCase):
 def test_native_coord(self):
  self.assertEqual(native_xyxy((0,0,1280,720),640,360),(0,0,640,360))
  self.assertEqual(native_xyxy((320,620,450,700),640,360),(160,310,225,350))
 def test_unknown_canvas(self):
  self.assertEqual(locate(Image.new('RGB',(960,540)))['status'],'unsupported_native_size')
 def test_flat_dark_scene_abstains(self):
  self.assertEqual(locate(Image.new('RGB',(1280,720)))['status'],'flat_shop_region_withheld')
 def test_flat_bright_scene_abstains(self):
  self.assertEqual(locate(Image.new('RGB',(640,360),'white'))['status'],'divider_support_withheld')
 def test_profile_geometry_same_shape_at_each_native_resolution(self):
  for w,h in [(1280,720),(640,360)]:
   im=Image.new('RGB',(w,h),(120,50,210));dr=ImageDraw.Draw(im)
   for x in BOUND:
    l,t,r,b=native_xyxy((x-4,620,x+4,690),w,h);dr.rectangle((l,t,r,b),fill=(10,10,10))
   dr.rectangle(native_xyxy((345,635,400,680),w,h),fill='white')
   ans=locate(im);self.assertEqual(ans['status'],'localized_profile_candidate');self.assertEqual(len(ans['slots']),5)
   self.assertTrue(all(0<=s['art'][0]<s['art'][2]<=w and 0<=s['art'][1]<s['art'][3]<=h for s in ans['slots']))
   self.assertTrue(all(s['visibility']=='candidate_only' for s in ans['slots']))
 def test_price_complete_token(self):
  crop=Image.new('RGB',(12,18),'white')
  for token in ('1','7',' 4 '):self.assertEqual(Stub(token).price(crop),int(token))
  for token in ('','11','4?','+1','a2','8','0','２','1 2'):self.assertIsNone(Stub(token).price(crop))
 def test_dark_price_rejects_before_ocr(self):
  o=Stub('4');self.assertIsNone(o.price(Image.new('RGB',(12,18),'black')));self.assertEqual(o.called,0)
if __name__=='__main__':unittest.main()
