"""Generated-only viewport routing/coordinate checks; no real data or weights."""
import unittest
from PIL import Image,ImageDraw
import native720_viewport_router as vp
class ViewportTest(unittest.TestCase):
    def setUp(self):
        self.board=Image.new('RGB',(1280,720),(95,108,123));d=ImageDraw.Draw(self.board);d.rectangle((500,0,780,40),fill=(30,40,45));d.rectangle((170,570,1120,719),fill=(23,25,30))
    def test_exact_inner_centered(self):
        a=Image.new('RGB',(1600,960),(12,12,12));a.paste(self.board,(160,120));r=vp.route(a);self.assertTrue(r['eligible']);self.assertEqual(r['source_viewport_xyxy'],[160,120,1440,840]);self.assertTrue(r['exact_1280_pixels'])
    def test_asymmetric_and_low_res_refusal(self):
        a=Image.new('RGB',(1600,900),(10,10,10));a.paste(self.board,(0,0));self.assertFalse(vp.route(a)['eligible']);self.assertFalse(vp.route(self.board.resize((960,540)))['eligible']);self.assertTrue(vp.route(a,[0,0,1280,720])['eligible'])
    def test_untrusted_crop_refused(self):
        for q in ([-1,0,1280,720],[0,0,1279,720],[0,0,1280.,720],[0,0,1280,721]):self.assertFalse(vp.route(self.board,q)['eligible'])
    def test_coordinate_mapping(self):
        self.assertEqual(vp.source_box([0,0,1280,720],[160,120,1440,840]),[160,120,1440,840]);self.assertEqual(vp.source_box([1,1,3,4],[0,0,1920,1080]),[1,1,5,6])
    def test_normalized_evidence_scoped(self):
        a=Image.new('RGB',(1600,960),(12,12,12));a.paste(self.board,(160,120));b=[10,12,20,30]
        def stub(im):
            self.assertEqual(im.tobytes(),self.board.tobytes());return {'status':'research_candidate_only','fields':{f:{'value':1,'roi':b,'reason':'stub','attempts':[{'roi':b,'guard_roi':[9,11,21,31]}],'accepted_game_state':None} for f in vp.F},'game_state':None}
        z=vp.predict_with(a,stub);f=z['fields'][vp.F[0]];self.assertEqual(f['roi'],[170,132,180,150]);self.assertEqual(f['normalized_roi_xyxy'],b);self.assertEqual(f['attempts'][0]['normalized_evidence']['guard_roi'],[9,11,21,31]);self.assertIsNone(z['game_state'])
    def test_no_model_call_unsupported(self):
        z=vp.predict_with(Image.new('RGB',(640,360)),lambda _:self.fail('unexpected model call'));self.assertTrue(all(x['value'] is None for x in z['fields'].values()))
if __name__=='__main__':unittest.main()
