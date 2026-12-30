import unittest
from offline_adapters import *
def tok(s,box,score=.95):return {'text':s,'bbox':box,'score':score}
class Tests(unittest.TestCase):
 def test_anchor_zero(self):
  tokens=[tok('Gold',(0,0,20,10)),tok('0',(23,0,29,10)),tok('999',(2,25,15,35))]
  self.assertEqual(read_after_anchor(tokens,['gold'],'gold')['value'],0)
 def test_anchor_distractor(self):
  tokens=[tok('Gold',(0,0,20,10)),tok('Lvl 7',(21,0,51,10)),tok('10',(22,20,34,30))]
  self.assertIsNone(read_after_anchor(tokens,['gold'],'gold')['value'])
 def test_ambiguous_anchor(self):
  tokens=[tok('Gold',(0,0,20,10)),tok('Gold',(0,30,20,40)),tok('10',(21,0,32,10))]
  self.assertIsNone(read_after_anchor(tokens,['gold'],'gold')['value'])
 def test_xp(self):
  self.assertEqual(typed('xp','4/10'),{'current':4,'required':10});self.assertIsNone(typed('xp','14/10'))
 def test_roster(self):
  roster=[{'id':'A','name':'Akali K/DA'},{'id':'B','name':'Akali True Damage'}]
  self.assertEqual(match_roster('Akali K/DA',roster)['id'],'A');self.assertIsNone(match_roster('Akali',roster)['id'])
 def test_repeated_number_and_zero(self):
  t=glyph_templates()
  for val in ['11','100','0','10']:
   self.assertEqual(read_templates(compose(val,t),t,'gold')['value'],int(val))
 def test_blank(self):
  self.assertIsNone(read_templates(Image.new('L',(70,25)),glyph_templates(),'gold')['value'])
if __name__=='__main__':unittest.main()
