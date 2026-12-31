import unittest
from unittest.mock import patch
from PIL import Image
import channel_dispatch as d
class ChannelGate(unittest.TestCase):
 def test_explicit_and_fallback(self):
    with patch.object(d,'item_shapes_channels',return_value=['channel']),patch.object(d,'item_shapes_dispatch',return_value=['previous']):
      self.assertEqual(d.item_shapes_channel_dispatch(Image.new('RGB',(640,360)),64),['previous'])
      self.assertEqual(d.item_shapes_channel_dispatch(Image.new('RGB',(640,360)),64,use_channels=True),['channel'])
      self.assertEqual(d.item_shapes_channel_dispatch(Image.new('L',(640,360)),64,use_channels=True),['previous'])
      self.assertEqual(d.item_shapes_channel_dispatch(Image.new('RGB',(800,600)),64,use_channels=True),['previous'])
