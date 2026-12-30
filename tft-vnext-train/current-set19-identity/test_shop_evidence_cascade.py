import unittest
from shop_evidence_cascade import normalize,observe
class Matcher:
 def __init__(self,accepted,top):self.accepted=accepted;self.top=top
 def predict(self,art,threshold):return {'canonical_id':self.accepted,'ranked':[(self.top,.4)]}
class Engine:
 def __init__(self,text):self.text=text;self.calls=0
 def read(self,im):self.calls+=1;return self.text
class CascadeTests(unittest.TestCase):
 def test_art_short_circuits(self):
  e=Engine('bad'); r=observe(None,None,Matcher('one','one'),{},e,{})
  self.assertEqual(r['fused'],'one');self.assertEqual(e.calls,0)
 def test_unique_exact_agreement(self):
  e=Engine('Dr. Mundo\n');r=observe(None,None,Matcher(None,'mundo'),{},e,{'drmundo':{'mundo'}})
  self.assertEqual(r['fused'],'mundo');self.assertEqual(r['kind'],'exact_text_and_art_rank1')
 def test_wrong_exact_and_fuzzy_and_blank_abstain(self):
  for text in ('X','Sonaa',''):
   r=observe(None,None,Matcher(None,'sona'),{},Engine(text),{'sona':{'sona'},'x':{'x'}})
   self.assertIsNone(r['fused'])
 def test_duplicate_display_name_abstains(self):
  r=observe(None,None,Matcher(None,'akali1'),{},Engine('Akali'),{'akali':{'akali1','akali2'}})
  self.assertIsNone(r['fused'])
 def test_normalize_handles_apostrophes(self):self.assertEqual(normalize('Kai’Sa'),normalize("Kai'Sa"))
if __name__=='__main__':unittest.main()
