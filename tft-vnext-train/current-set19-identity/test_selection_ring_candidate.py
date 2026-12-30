import unittest,hashlib
from selection_ring_candidate import *
from PIL import Image,ImageDraw
H='0'*64
class TestRing(unittest.TestCase):
 def scene(self,kind='ring',two=False):
  im=Image.new('RGB',(160,120),(48,50,30));d=ImageDraw.Draw(im)
  colors=(125,220,255)
  for x in (45,110) if two else (45,):
   if kind=='ring':d.ellipse((x-14,74,x+14,86),outline=colors,width=2)
   elif kind=='filled':d.ellipse((x-14,74,x+14,86),fill=colors)
   elif kind=='arc':d.arc((x-14,74,x+14,86),start=0,end=100,fill=colors,width=2)
  return im
 def observations(self,two=False):
  return [dict(observation_id=str(x),source_sha256=H,bbox_xyxy_px=[x-15,40,x+15,80],point_xy_px=[x,80])for x in ((45,110) if two else (45,))]
 def panel(self):return dict(source_sha256=H,visible_unit_panel_reviewed=True,panel_evidence_id='panel')
 def test_ring_candidate_only(self):
  o=associate_candidates(self.scene(),H,[160,120],self.observations(),self.panel());self.assertEqual(o['spatial_candidate_id'],'45');self.assertIsNone(o['canonical_id']);self.assertFalse(o['association_verified'])
 def test_competing_rings_abstain(self):
  o=associate_candidates(self.scene(two=True),H,[160,120],self.observations(two=True),self.panel());self.assertIsNone(o['spatial_candidate_id']);self.assertEqual(o['status'],'competing_ring_shapes')
 def test_panel_missing_keeps_unlinked(self):
  o=associate_candidates(self.scene(),H,[160,120],self.observations());self.assertIsNone(o['spatial_candidate_id'])
 def test_blank_and_arc(self):
  for kind in ('blank','arc'):
   o=associate_candidates(self.scene(kind),H,[160,120],self.observations(),self.panel());self.assertIsNone(o['spatial_candidate_id'],kind)
 def test_source_binding(self):
  with self.assertRaises(ValueError):associate_candidates(self.scene(),H,[160,120],[self.observations()[0]|{'source_sha256':'1'*64}],self.panel())
 def test_bright_disk_never_promotes(self):
  # Disk edges can look like annulus at another radius; even if rank candidate
  # exists, no identity/verified association is ever populated.
  o=associate_candidates(self.scene('filled'),H,[160,120],self.observations(),self.panel());self.assertIsNone(o['canonical_id']);self.assertFalse(o['association_verified'])
if __name__=='__main__':unittest.main()
