import unittest
from PIL import Image,ImageDraw
from item_group_correspondence_candidate import rank_groups
H='0'*64
def fixture():
 im=Image.new('RGB',(180,100),(20,20,20));d=ImageDraw.Draw(im)
 for x,y,k in [(10,10,0),(35,10,1),(10,55,0),(35,55,1),(80,55,2),(105,55,3)]:
  d.rectangle((x,y,x+19,y+19),fill=['navy','orange','darkgreen','purple'][k]);d.polygon([(x+3,y+3),(x+16,y+5),(x+9,y+17)],fill=['cyan','yellow','lime','magenta'][k])
 return im
def g(boxes,body=None,**kw):return {'source_sha256':H,'visibility':'complete_visible_square_group','geometry_reviewed_or_proposed':True,'icon_bboxes':boxes,'body_observation_id':body}|kw
class Tests(unittest.TestCase):
 def panel(self):return g([[10,10,30,30],[35,10,55,30]])
 def groups(self):return [g([[10,55,30,75],[35,55,55,75]],'a'),g([[80,55,100,75],[105,55,125,75]],'b')]
 def test_clear_review_candidate_only(self):
  r=rank_groups(fixture(),H,self.panel(),self.groups(),competitor_set_complete_reviewed=True);self.assertEqual(r['spatial_candidate_id'],'a');self.assertFalse(r['association_verified']);self.assertIsNone(r['canonical_identity'])
 def test_unknown_and_incomplete_abstain(self):
  self.assertIsNone(rank_groups(fixture(),H,self.panel(),self.groups())['spatial_candidate_id'])
  gs=self.groups();gs[1]['visibility']='partly_hidden';self.assertIsNone(rank_groups(fixture(),H,self.panel(),gs,competitor_set_complete_reviewed=True)['spatial_candidate_id'])
 def test_equal_competitors(self):
  a=self.groups()[0];b=a|{'body_observation_id':'other'};r=rank_groups(fixture(),H,self.panel(),[a,b],competitor_set_complete_reviewed=True);self.assertEqual(r['status'],'ambiguous_group_appearance')
 def test_unreviewed_zero_never_excludes_competitor(self):
  gs=self.groups();gs[1]['icon_bboxes']=[];self.assertIsNone(rank_groups(fixture(),H,self.panel(),gs,competitor_set_complete_reviewed=True)['spatial_candidate_id'])
 def test_source_binding(self):
  gs=self.groups();gs[1]['source_sha256']='1'*64
  with self.assertRaises(ValueError):rank_groups(fixture(),H,self.panel(),gs)
if __name__=='__main__':unittest.main()
