import unittest
from unittest.mock import patch
from PIL import Image
import dispatch
class GateTests(unittest.TestCase):
 def test_default_prior_even_on_supported(self):
    im=Image.new('RGB',(640,360))
    with patch.object(dispatch,'item_shapes',return_value=['prior']) as a,patch.object(dispatch,'item_shapes_stride',side_effect=AssertionError('not opt-in')):
      self.assertEqual(dispatch.item_shapes_dispatch(im,16),['prior']);a.assert_called_once_with(im,16)
 def test_only_verified_rgb_shape(self):
    with patch.object(dispatch,'item_shapes',return_value=['prior']),patch.object(dispatch,'item_shapes_stride',return_value=['stride']):
      for size in dispatch.VALIDATED_RGB_SIZES:self.assertEqual(dispatch.item_shapes_dispatch(Image.new('RGB',size),16,use_stride=True),['stride'])
      for mode,size in [('L',(640,360)),('RGBA',(1280,720)),('I',(640,360)),('RGB',(800,600)),('RGB',(40,40))]:
        self.assertEqual(dispatch.item_shapes_dispatch(Image.new(mode,size),16,use_stride=True),['prior'])
 def test_existing_unsupported_geometry_and_cap_behavior(self):
    self.assertEqual(dispatch.item_shapes_dispatch(Image.new('RGB',(40,40)),16,use_stride=True),[])
    with self.assertRaises(ValueError):dispatch.item_shapes_dispatch(Image.new('RGB',(640,360)),129,use_stride=True)
