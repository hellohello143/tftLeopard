import io,unittest
from PIL import Image
from gate import run,norm
class Test(unittest.TestCase):
 def test_unknown(self):
    x=io.BytesIO();Image.new('RGB',(1280,720),'gray').save(x,format='PNG');self.assertFalse(run(x.getvalue())['pane_visual_candidate'])
 def test_blank(self):
    x=io.BytesIO();Image.new('RGB',(1280,720),'black').save(x,format='PNG');a=run(x.getvalue(),[0,0,1280,720]);self.assertFalse(a['pane_visual_candidate']);self.assertEqual(a['rows'],[]);self.assertFalse(a['state_write']);self.assertIsNone(a['canonical_state'])
 def test_literal_accent(self):self.assertNotEqual(norm('Daño'),norm('Dano'))
if __name__=='__main__':unittest.main()
