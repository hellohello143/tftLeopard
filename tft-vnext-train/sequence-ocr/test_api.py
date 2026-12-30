import hashlib,inspect,unittest
from PIL import Image,ImageDraw,ImageFont
from predictor import predict_crop
class Contract(unittest.TestCase):
    def test_no_truth_input(self):
        self.assertEqual(list(inspect.signature(predict_crop).parameters),['crop','field'])
    def test_bad_field(self):
        with self.assertRaises(ValueError):predict_crop(Image.new('RGB',(26,19)),'wrong')
    def test_too_small_crop(self):
        result=predict_crop(Image.new('RGB',(4,4)),'phase.round_raw')
        self.assertIsNone(result['value']);self.assertEqual(result['reason'],'unsupported_legacy_box_size')
    def test_blank_should_abstain(self):
        for field,w in [('phase.round_raw',26),('lobby.level',35),('economy.gold',21)]:
            im=Image.new('RGB',(w,19),(20,20,20))
            a=predict_crop(im,field);b=predict_crop(im,field)
            self.assertEqual(a,b);self.assertIsNone(a['value'])
            self.assertEqual(a['roi_sha256_pixels_rgb'],hashlib.sha256(im.tobytes()).hexdigest())
    def test_output_schema(self):
        im=Image.new('RGB',(26,19),(20,20,20));ImageDraw.Draw(im).text((7,3),'5-3',font=ImageFont.load_default(size=8),fill=(225,225,225))
        r=predict_crop(im,'phase.round_raw')
        self.assertTrue(r['value'] is None or isinstance(r['value'],str))
        self.assertGreaterEqual(r['score'],0);self.assertLessEqual(r['score'],1)
        self.assertIn('not_TFT_calibrated',r['score_type'])
if __name__=='__main__':unittest.main()
