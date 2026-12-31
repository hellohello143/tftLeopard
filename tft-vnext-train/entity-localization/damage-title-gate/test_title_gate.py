from unittest import TestCase,main
from unittest.mock import patch
from PIL import Image
import io
from title_gate import run,exact_title,norm
class Fake:
 def __init__(self,x):self.x=iter(x)
 def read(self,im):return next(self.x)
class Tests(TestCase):
 def test_unknown(self):
    im=Image.new('RGB',(1280,720),'black');b=io.BytesIO();im.save(b,format='PNG');a=run(b.getvalue(),None);self.assertEqual(a['row_candidates'],[]);self.assertFalse(a['state_write'])
 def test_no_row_fallback(self):
    im=Image.new('RGB',(1280,720),'black');b=io.BytesIO();im.save(b,format='PNG')
    with patch('title_gate.locate',side_effect=AssertionError('row detector should not execute')):self.assertFalse(run(b.getvalue(),[0,0,1280,720])['damage_pane_candidate'])
 def test_exact_alias_and_accent(self):
    im=Image.new('RGB',(640,360),'black');q=Fake([('Daño infligido',.98),('Daño infligido',.94)])
    with patch('title_gate.proposals',return_value=[[572,90,630,105]]):self.assertEqual(exact_title(im,[0,0,640,360],q,['Daño infligido'])['title_candidate'],'Daño infligido')
    self.assertNotEqual(norm('Dano infligido'),norm('Daño infligido'))
 def test_disagreement_abstains(self):
    im=Image.new('RGB',(640,360),'black');q=Fake([('Damage Dealt',.99),('Damage Deal',.98)])
    with patch('title_gate.proposals',return_value=[[572,90,630,105]]):self.assertIsNone(exact_title(im,[0,0,640,360],q)['title_candidate'])
if __name__=='__main__':main()
