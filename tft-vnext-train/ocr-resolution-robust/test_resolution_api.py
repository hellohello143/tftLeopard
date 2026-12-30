"""Procedural fixture-only contract/polarity tests, no external source pixels."""
import hashlib,inspect,unittest
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from resolution_predictor import predict_native_crop,predict_crop,predict_crop_strict
from train_resolution import to_features_native
class ResolutionAPI(unittest.TestCase):
    def test_no_inference_truth_parameter(self):
        self.assertEqual(list(inspect.signature(predict_native_crop).parameters),['crop','field','pixel_aspect_restore','strict'])
    def test_aspect_and_field_validation(self):
        im=Image.new('RGB',(25,19))
        with self.assertRaises(ValueError):predict_native_crop(im,'economy.gold',0.)
        with self.assertRaises(ValueError):predict_native_crop(im,'wrong',1.)
    def test_polarity_invariance(self):
        im=Image.new('L',(42,30),10);d=ImageDraw.Draw(im);d.rectangle((8,5,12,23),fill=240);d.rectangle((18,8,22,23),fill=240)
        a,_=to_features_native(im,1.);b,_=to_features_native(ImageOps.invert(im),1.)
        np.testing.assert_array_equal(a,b)
    def test_empty_crop_abstention_all_fields(self):
        for f in ['phase.round_raw','lobby.level','economy.gold']:
            for bg in [20,220]:
                im=Image.new('RGB',(25,19),(bg,bg,bg));r=predict_native_crop(im,f)
                self.assertIsNone(r['value'],(f,bg,r))
    def test_native_contract_and_legacy(self):
        field='phase.round_raw'; im=Image.new('RGB',(26,19),(20,20,20));ImageDraw.Draw(im).text((7,5),'5-3',fill=(225,225,225))
        r=predict_crop(im,field);q=predict_crop_strict(im,field)
        self.assertTrue(r['value'] is None or isinstance(r['value'],str))
        self.assertEqual(r['roi_sha256_pixels_rgb'],hashlib.sha256(im.tobytes()).hexdigest())
        self.assertTrue(0<=r['score']<=1);self.assertTrue(0<=q['score']<=1)
if __name__=='__main__':unittest.main(verbosity=2)
