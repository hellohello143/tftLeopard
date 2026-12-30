import unittest
from PIL import Image
from level_predictor import predict_crop,predict_native_crop
class TestLevel(unittest.TestCase):
    def test_veto(self):
        self.assertIsNone(predict_native_crop(Image.new('RGB',(25,19)),visibility_eligible=False)['value'])
    def test_field_scope(self):
        with self.assertRaises(ValueError):predict_crop(Image.new('RGB',(35,19)),'economy.gold')
    def test_blank_and_range(self):
        for color in (20,220):
            r=predict_native_crop(Image.new('RGB',(25,19),(color,color,color)));self.assertIsNone(r['value'])
        im=Image.new('RGB',(25,19));v=predict_native_crop(im)['value'];self.assertTrue(v is None or 1<=v<=10)
if __name__=='__main__':unittest.main(verbosity=2)
