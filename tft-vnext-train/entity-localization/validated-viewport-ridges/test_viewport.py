import io,json,unittest
from PIL import Image,ImageDraw
from viewport import run
def bytes(im):b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
def scene():
 im=Image.new('RGB',(640,360),(90,90,90));d=ImageDraw.Draw(im);d.rectangle([290,140,314,141],fill=(20,230,40));return im
class Tests(unittest.TestCase):
 def test_unknown(self):
    d=bytes(scene());self.assertEqual(run(d)['candidates'],[]);self.assertEqual(run(d,'board_verified')['reason'],'board_or_viewport_unverified')
 def test_unsupported(self):
    d=bytes(Image.new('RGB',(1600,900),'gray'));self.assertEqual(run(d,'board_verified',[0,0,1600,900])['reason'],'unsupported_exact_viewport_scale')
 def test_offset_scale(self):
    a=scene();im=Image.new('RGB',(2700,1500),'black');im.paste(a.resize((2560,1440),Image.Resampling.NEAREST),(70,20));d=bytes(im);q=run(d,'board_verified',[70,20,2630,1460]);self.assertEqual(q['viewport_scale'],4);self.assertTrue(q['candidates']);self.assertEqual(q['frame_size'],[2700,1500]);self.assertTrue(all(v['bbox_xyxy_px'][0]>=70 and not v['foot_contact_observed'] and v['unit_id'] is None and v['cell'] is None for v in q['candidates']))
 def test_occlusion_explicit(self):
    im=scene();d=bytes(im);r=run(d,'board_verified',[0,0,640,360]);self.assertTrue(r['candidates']);bb=r['candidates'][0]['bbox_xyxy_px'];o=run(d,'board_verified',[0,0,640,360],[bb]);self.assertTrue(o['withheld_candidate_regions']);self.assertTrue(all(v['status']=='withheld_known_occlusion' and v['occupancy']=='unknown' for v in o['withheld_candidate_regions']))
 def test_odd_invalid(self):
    with self.assertRaises(ValueError):run(bytes(scene()),'board_verified',[0,0,641,360])
if __name__=='__main__':unittest.main()
