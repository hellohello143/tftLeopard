from unittest import TestCase,main
from PIL import Image,ImageDraw
import io,hashlib
from viewport_damage import run,locate
def b(im):x=io.BytesIO();im.save(x,format='PNG');return x.getvalue()
def synthetic():
 im=Image.new('RGB',(640,360),(20,30,27));d=ImageDraw.Draw(im)
 for y in (105,121,137,153):
    d.rectangle([599,y,626,y+2],fill=(240,80,12))
    for x in range(600,622,4):d.rectangle([x,y-8,x+1,y-5],fill=(230,230,230))
 return im
class Test(TestCase):
 def test_unknown(self):self.assertEqual(run(b(synthetic()))['candidates'],[])
 def test_full_same(self):
    im=synthetic();q=run(b(im),'damage_panel_visible',[0,0,640,360]);self.assertTrue(q['candidates'])
    legacy=locate(im);self.assertEqual([x['row_bbox_xyxy'] for x in q['candidates']],[x['row_bbox_xyxy'] for x in legacy]);self.assertTrue(all(x['numeric_damage'] is None and x['canonical_unit_id'] is None for x in q['candidates']))
 def test_offset4x(self):
    im=synthetic();x=Image.new('RGB',(2700,1500),'black');x.paste(im.resize((2560,1440),Image.Resampling.NEAREST),(70,20));q=run(b(x),'damage_panel_visible',[70,20,2630,1460]);self.assertTrue(q['candidates']);self.assertEqual(q['viewport_scale'],4);self.assertEqual(q['frame_size'],[2700,1500])
 def test_mask(self):
    im=synthetic();data=b(im);q=run(data,'damage_panel_visible',[0,0,640,360]);bb=q['candidates'][0]['row_bbox_xyxy'];m=run(data,'damage_panel_visible',[0,0,640,360],[bb]);self.assertTrue(m['withheld_candidate_regions']);self.assertTrue(all(v['status']=='withheld_known_occlusion' and v['numeric_damage'] is None for v in m['withheld_candidate_regions']))
if __name__=='__main__':main()
