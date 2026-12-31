import sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import raw_padded as r
class Tests(unittest.TestCase):
 def good(self):return {'pp_views':[{'pair':'3-2','literal_dash':True,'score':.95},{'pair':None,'literal_dash':False,'score':.1}],'fast_views':[None,'3-2'],'source_guard_roi':[1,1,16,9]}
 def test_clean(self):self.assertEqual(r.eligible_readback(self.good()),'3-2')
 def test_low_and_missing_literal(self):
    q=self.good();q['pp_views'][0]['score']=.89;self.assertIsNone(r.eligible_readback(q));q=self.good();q['pp_views'][0]['literal_dash']=False;self.assertIsNone(r.eligible_readback(q))
 def test_conflicting_low_pp(self):
    q=self.good();q['pp_views'][1]['pair']='3-3';self.assertIsNone(r.eligible_readback(q))
 def test_fast_conflict(self):
    q=self.good();q['fast_views']=['3-3',None];self.assertIsNone(r.eligible_readback(q))
 def test_same_rail_required(self):
    im=Image.new('RGB',(640,360));b=[10,10,20,18];q=r.old.v2.enlarged(b,1,1)
    with patch.object(r.old,'complete_support',return_value=True),patch.object(r.old,'dash_evidence',return_value=True),patch.object(r.old,'linked_rail',side_effect=[{'source_track_roi':[1,2,3,4],'layout':'expanded'},{'source_track_roi':[1,2,3,5],'layout':'expanded'}]):
        self.assertFalse(r.same_rail(im,b,q,[]))
 def test_exact_guard_required(self):
    self.assertFalse(r.same_rail(Image.new('RGB',(640,360)),[10,10,20,18],[8,8,21,19],[]))
if __name__=='__main__':unittest.main()
