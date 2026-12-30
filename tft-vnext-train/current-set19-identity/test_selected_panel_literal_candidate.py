import unittest
from PIL import Image
from types import SimpleNamespace
from selected_panel_literal_candidate import PanelLiteral
H='0'*64
class Tests(unittest.TestCase):
 def model(self,text='Qiyana',art='q',aliases=None):
  m=object.__new__(PanelLiteral);m.ocr=SimpleNamespace(read=lambda im:text);m.matcher=SimpleNamespace(predict=lambda im,th:{'canonical_id':art});m.th={};m.alias=aliases or {'q':{'en_US':'Qiyana','pt_BR':'Qiyana'}};return m
 def panel(self):return {'source_sha256':H,'reviewed_visible_detail_panel':True,'panel_outer_xyxy':[1114,119,1280,550]}
 def test_exact_agreement_candidate_only(self):
  r=self.model().candidate(Image.new('RGB',(1280,720)),H,self.panel(),'pt_BR');self.assertEqual(r['corroborated_reference_candidate'],'q');self.assertIsNone(r['canonical_identity']);self.assertIsNone(r['body_association'])
 def test_ambiguous_printed_akali_never_resolved(self):
  m=self.model('Akali','a',{'a':{'pt_BR':'Akali'},'b':{'pt_BR':'Akali'}})
  r=m.candidate(Image.new('RGB',(1280,720)),H,self.panel(),'pt_BR');self.assertEqual(r['literal_text_candidate'],'Akali');self.assertIsNone(r['corroborated_reference_candidate']);self.assertEqual(r['status'],'unmapped_or_ambiguous_literal')
 def test_gate_disagrees_or_abstains(self):
  for art in ('other',None):
   r=self.model(art=art).candidate(Image.new('RGB',(1280,720)),H,self.panel(),'en_US');self.assertIsNone(r['corroborated_reference_candidate'])
 def test_unreviewed_or_profile_unsupported(self):
  for p in ({},self.panel()|{'source_sha256':'1'*64},self.panel()|{'panel_outer_xyxy':[10,10,200,500]}):
   r=self.model().candidate(Image.new('RGB',(1280,720)),H,p,'en_US');self.assertIsNone(r['literal_text_candidate'])
 def test_unsupported_locale_keeps_art_unconfirmed_only(self):
  r=self.model().candidate(Image.new('RGB',(1280,720)),H,self.panel(),'ko_KR');self.assertEqual(r['portrait_art_candidate'],'q');self.assertIsNone(r['literal_text_candidate']);self.assertIsNone(r['corroborated_reference_candidate'])
if __name__=='__main__':unittest.main()
