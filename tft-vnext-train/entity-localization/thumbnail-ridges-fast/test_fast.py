import unittest,sys,tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import fast_ridges
from frame import run
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'thumbnail-ridges'));from ridges import locate
class Test(unittest.TestCase):
    def test_noise_and_edges(self):
        rng=np.random.default_rng(125)
        for size in [(640,360),(800,450),(480,270)]:
            z=rng.integers(0,255,(size[1],size[0],3),dtype=np.uint8);im=Image.fromarray(z);d=ImageDraw.Draw(im)
            for x,y in [(94,26),(522,258),(400,200),(300,45)]:
                d.rectangle((x-10,y,x+10,y+1),fill=(0,255,0))
            self.assertEqual(locate(im,32),fast_ridges.locate(im,32))
    def test_empty(self):self.assertEqual(fast_ridges.locate(Image.new('RGB',(640,360),'gray'),8),[])
    def test_cli_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'input.png';im=Image.new('RGB',(640,360),'gray');d=ImageDraw.Draw(im);d.line((280,120,305,120),fill='lime',width=2);im.save(f)
            self.assertEqual(run(f)['candidates'],[]);r=run(f,'board_verified')
            self.assertEqual(r['frame_size'],[640,360]);self.assertTrue(r['candidates']);self.assertEqual(r['coordinates'],'source_pixel_xyxy_half_open');self.assertEqual(len(r['source_sha256']),64)
            for c in r['candidates']:self.assertIsNone(c['unit_id']);self.assertIsNone(c['cell']);self.assertFalse(c['foot_contact_observed']);self.assertEqual(c['occupancy'],'unknown')
    def test_cap_guard(self):
        with self.assertRaises(ValueError):run(Path('not-needed'),'board_verified',0)
if __name__=='__main__':unittest.main()
