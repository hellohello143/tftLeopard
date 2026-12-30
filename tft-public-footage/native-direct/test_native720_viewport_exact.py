"""Generated-only exact viewport route and original-coordinate parity tests."""
import unittest
import numpy as np
from PIL import Image,ImageDraw
import native720_viewport_router as old
import native720_viewport_exact as new
class ExactViewportTest(unittest.TestCase):
    def setUp(self):self.content=Image.new('RGB',(1280,720),(91,127,155));d=ImageDraw.Draw(self.content);d.rectangle((490,0,785,32),fill=(30,45,48));d.rectangle((200,580,1100,719),fill=(23,24,26))
    def compare(self,im,d=None):self.assertEqual(old.route(im,d),new.route(im,d))
    def test_high_resolution_direct(self):
        for sz in [(1280,720),(1920,1080),(2560,1440)]:self.compare(self.content.resize(sz,Image.Resampling.LANCZOS))
    def test_full_resolution_matte_verification(self):
        a=Image.new('RGB',(1600,960),(12,12,12));a.paste(self.content,(160,120));self.compare(a);self.assertEqual(new.route(a)['source_viewport_xyxy'],[160,120,1440,840])
        # A single original pixel invisible to sampled row probe cannot be
        # ignored by final full-res uniform strip verification.
        a.putpixel((3,3),(120,120,120));self.compare(a);self.assertFalse(new.route(a)['eligible'])
    def test_displaced_and_declared(self):
        a=Image.new('RGB',(1600,900),(10,10,10));a.paste(self.content,(0,0));self.compare(a);self.compare(a,[0,0,1280,720]);self.assertFalse(new.route(a)['eligible'])
    def test_near_color_subthreshold_edge(self):
        a=self.content.copy();d=ImageDraw.Draw(a);d.rectangle((0,0,1279,3),fill=(5,5,5));self.compare(a);self.assertEqual(new.route(a)['source_viewport_xyxy'],[0,0,1280,720])
    def test_exact_output_stub_source_coordinates(self):
        a=Image.new('RGB',(1600,960),(12,12,12));a.paste(self.content,(160,120));b=[1,2,20,22]
        def f(im):self.assertEqual(im.tobytes(),self.content.tobytes());return {'status':'research_candidate_only','fields':{k:{'value':1,'roi':b,'reason':'stub','attempts':[{'roi':b}],'accepted_game_state':None} for k in old.F},'game_state':None}
        x=old.predict_with(a,f);y=new.predict_with(a,f);x.pop('elapsed_ms');y.pop('elapsed_ms');self.assertEqual(x,y)
if __name__=='__main__':unittest.main()
