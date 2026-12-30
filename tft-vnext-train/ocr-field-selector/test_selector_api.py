import unittest,inspect
from PIL import Image
from selector_predictor import predict_native_crop,predict_crop
class SelectorTests(unittest.TestCase):
    def test_no_truth_argument(self):
        self.assertEqual(list(inspect.signature(predict_native_crop).parameters),['crop','field','pixel_aspect_restore','strict','visibility_eligible'])
    def test_automatic_veto_returns_null_without_load(self):
        r=predict_native_crop(Image.new('RGB',(20,20)), 'economy.gold',1.,visibility_eligible=False)
        self.assertIsNone(r['value']);self.assertEqual(r['reason'],'upstream_machine_visibility_veto')
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):predict_native_crop(Image.new('RGB',(20,20)), 'bogus')
        with self.assertRaises(ValueError):predict_native_crop(Image.new('RGB',(20,20)), 'economy.gold',1.,visibility_eligible='hidden')
    def test_blank_candidate_output(self):
        for field in ['phase.round_raw','lobby.level','economy.gold']:
            r=predict_native_crop(Image.new('RGB',(26,19),(18,18,18)),field)
            self.assertIsNone(r['value'],(field,r))
            self.assertTrue(0<=r['score']<=1)
if __name__=='__main__':unittest.main(verbosity=2)
