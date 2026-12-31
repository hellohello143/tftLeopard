import unittest
from unittest.mock import patch
from PIL import Image
import sat_dispatch as d
class Gate(unittest.TestCase):
 def test_opt_in_only(self):
    with patch.object(d,'item_shapes_sat',return_value=['candidate']),patch.object(d,'item_shapes_channel_dispatch',return_value=['previous']):
      self.assertEqual(d.item_shapes_sat_dispatch(Image.new('RGB',(640,360))),['previous'])
      self.assertEqual(d.item_shapes_sat_dispatch(Image.new('RGB',(640,360)),use_sat=True),['candidate'])
      self.assertEqual(d.item_shapes_sat_dispatch(Image.new('L',(640,360)),use_sat=True),['previous'])
      self.assertEqual(d.item_shapes_sat_dispatch(Image.new('RGB',(800,600)),use_sat=True),['previous'])
