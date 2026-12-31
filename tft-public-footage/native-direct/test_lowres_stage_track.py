"""Generated-only 640 pair/physical rail policy tests; no checkpoint or data."""
import unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
import lowres_stage_track_candidate as s
class LowresTrackTest(unittest.TestCase):
    def setUp(self):self.im=Image.new('RGB',(640,360),(24,31,35));self.b=[240,10,254,18]
    def test_lost_separator_requires_both_independent_fast(self):
        a={'pair':'3-1','literal_dash':False,'score':.97};b={'pair':'3-1','literal_dash':False,'score':.94}
        for fs,expected in [(['3-1','3-1'],'3-1'),(['3-1',None],None),(['3-1','3-7'],None)]:
            with patch.object(s,'raw_pp',side_effect=[a,b]),patch.object(s,'fast_stage',side_effect=[{'value':x} for x in fs]):self.assertEqual(s.read(self.im,self.b)['value'],expected)
    def test_conflicting_pp_views_never_repaired(self):
        a={'pair':'3-1','literal_dash':True,'score':.98};b={'pair':'3-7','literal_dash':True,'score':.92}
        with patch.object(s,'raw_pp',side_effect=[a,b]) as m,patch.object(s,'fast_stage',return_value={'value':'3-1'}):self.assertIsNone(s.read(self.im,self.b)['value']);self.assertEqual(m.call_count,2)
    def test_extra_photometric_view_can_corroborate_unavailable(self):
        a={'pair':'1-1','literal_dash':True,'score':.95};b={'pair':None,'literal_dash':False,'score':.8};c={'pair':'1-1','literal_dash':True,'score':.96}
        with patch.object(s,'raw_pp',side_effect=[a,b,c]),patch.object(s,'fast_stage',return_value={'value':None}):self.assertEqual(s.read(self.im,self.b)['value'],'1-1')
    def test_fake_world_bar_not_rail(self):
        im=Image.new('RGB',(640,360),(90,100,110));d=ImageDraw.Draw(im);d.rectangle((310,22,457,25),fill=(5,8,10));d.rectangle((370,23,456,24),fill=(65,170,183));self.assertFalse(s.rail_context(im,{'bbox':[310,22,458,26]},'expanded')['eligible'])
    def test_source_edge_partial_rejected(self):
        im=Image.new('RGB',(640,360),(24,28,30));d=ImageDraw.Draw(im);d.rectangle((242,0,244,5),fill=(220,220,220));d.rectangle((249,0,251,5),fill=(220,220,220));self.assertFalse(s.complete_support(im,[240,0,254,7]))
    def test_no_overwrite_admitted_stage(self):
        z={'status':'research_candidate_only','fields':{s.F:{'value':'3-2','attempts':[]}}}
        with patch.object(s.base,'predict',return_value=z),patch.object(s,'proposals',side_effect=AssertionError('unexpected')):self.assertEqual(s.predict(self.im)['fields'][s.F]['value'],'3-2')
if __name__=='__main__':unittest.main()
