import tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from palette_target_query import PaletteTargetQuery,feature,square_rgb,sha
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'synthetic.png'
  im=Image.new('RGB',(100,80),(30,45,50));d=ImageDraw.Draw(im);d.rectangle((10,30,30,60),fill='orange');d.rectangle((50,30,70,60),fill='blue');im.save(self.p)
  self.im=im;self.h=sha(self.p.read_bytes());r=object.__new__(PaletteTargetQuery);r.aliases={'a':{'en_US':'Example'},'b':{'en_US':'Other'}}
  r.allowed={'a','b'};r.g={'labels':np.array(['a','b']),'palette':np.stack([feature(square_rgb(im.crop(b)),None)for b in ([8,25,35,65],[48,25,75,65])])};self.r=r
 def tearDown(self):self.tmp.cleanup()
 def inputs(self):
  n=[0,0,40,10];panel={'source_sha256':self.h,'reviewed_visible_panel':True,'reviewers':['one','two'],'name_bbox':n,'name_roi_sha256':sha(self.im.crop(n).tobytes()),'printed_name':'Example'}
  obs=[{'observation_id':k,'source_sha256':self.h,'bbox_xyxy_px':b,'crop_rgb_sha256':sha(self.im.crop(b).tobytes()),'visual_role':'plausible_unit_body'}for k,b in [('a-body',[8,25,35,65]),('b-body',[48,25,75,65])]]
  return panel,obs
 def run_(self,p,o):return self.r.rank(self.p,self.h,locale='en_US',group_key='fixture',panel_review=p,body_proposals=o)
 def test_rank_only_source_evidence(self):
  p,o=self.inputs();r=self.run_(p,o);self.assertEqual(r['strict_ranked_hypotheses'][0]['observation_id'],'a-body');self.assertIsNone(r['canonical_identity']);self.assertFalse(r['association_verified']);self.assertFalse(r['competitor_set_complete_verified'])
 def test_ambiguous_or_unreviewed_panel(self):
  p,o=self.inputs();p['reviewers']=['one'];self.assertEqual(self.run_(p,o)['status'],'panel_query_unreviewed')
  p,o=self.inputs();self.r.aliases['b']={'en_US':'Example'};self.assertEqual(self.run_(p,o)['status'],'ambiguous_or_unmapped_reference_query')
 def test_roi_and_source_hash(self):
  p,o=self.inputs();o[0]['crop_rgb_sha256']='0'*64
  with self.assertRaises(ValueError):self.run_(p,o)
  p,o=self.inputs();p['name_roi_sha256']='0'*64
  with self.assertRaises(ValueError):self.run_(p,o)
if __name__=='__main__':unittest.main()
