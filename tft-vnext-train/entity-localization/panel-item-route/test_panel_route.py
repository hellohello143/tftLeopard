import unittest
from PIL import Image
from panel_route import panel_proposals,search_geometry
class Contract(unittest.TestCase):
    def test_absent_does_not_read(self):
        class Poison:
            @property
            def size(self):raise AssertionError('must not read')
        for x in (None,[],{'panel_state':'unknown'},{'panel_state':'partial'}):
            self.assertEqual(panel_proposals(Poison(),x),[])
    def test_size_and_band(self):
        p=dict(panel_state='reviewed_visible_outer_panel',panel_outer_xyxy=[800,100,960,500])
        self.assertEqual(search_geometry((1280,720),p),([800,280,960,400],48))
    def test_invalid_or_overlarge(self):
        for q in ([0,0,400,600],[800,100,1300,500],[800,100,960,150],[800.,100,960,500]):
            self.assertIsNone(search_geometry((1280,720),dict(panel_state='reviewed_visible_outer_panel',panel_outer_xyxy=q)))
    def test_blank_never_known(self):
        im=Image.new('RGB',(1280,720))
        p=dict(panel_state='reviewed_visible_outer_panel',panel_outer_xyxy=[800,100,960,500])
        self.assertEqual(panel_proposals(im,p),[])
