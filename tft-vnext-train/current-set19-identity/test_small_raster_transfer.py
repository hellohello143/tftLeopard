import unittest
from PIL import Image
from small_raster_transfer import upper_rescue
from lowres_price_multiview import read_price_views
class OCR:
 def __init__(self,v):self.v=iter(v)
 def price(self,crop):return next(self.v)
class TestTransfer(unittest.TestCase):
 def test_upper_only_when_frozen_uncertain_and_agrees(self):
  p={'canonical_id':None,'ranked':[('a',.75),('b',.70)],'similarity':.75,'margin':.05}
  self.assertEqual(upper_rescue(p,('a',.8,.05)),'a')
  for q in [('b',.9,.1),('a',.69,.06),('a',.8,.03)]:self.assertIsNone(upper_rescue(p,q))
  self.assertIsNone(upper_rescue(p|{'canonical_id':'a'},('a',.8,.05)))
  self.assertIsNone(upper_rescue(p|{'margin':.01},('a',.8,.05)))
 def test_complete_consensus_or_abstain(self):
  im=Image.new('RGB',(32,32))
  cases=[([None,2,None,2,None,None],2),([2,None,None,None,None,None],None),([2,2,3,None,None,None],None),([None]*6,None)]
  for values,answer in cases:self.assertEqual(read_price_views(im,(10,10,16,19),OCR(values)),answer)
if __name__=='__main__':unittest.main()
