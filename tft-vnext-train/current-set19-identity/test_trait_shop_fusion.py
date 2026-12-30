import unittest
from trait_shop_fusion import TraitIndex,fuse
class TestFusion(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.idx=TraitIndex()
 def ctx(self,**kw):return dict(source_sha256='frame',card_art_sha256='card',same_card_association_verified=True,verified=True,trait_evidence_id='traits',cost_evidence_id='price',printed_traits=['HEARTSTEEL','학살자'],printed_cost=1)|kw
 def c(self,**kw):return self.idx.candidates('ko_KR',self.ctx(**kw),'frame','card')
 def test_exact_korean_and_price(self):
  a=self.c();b=self.c(printed_cost=4);self.assertEqual(len(a),1);self.assertEqual(len(b),1);self.assertNotEqual(a,b)
 def test_bad_source_slot_or_review(self):
  for kw in ({'source_sha256':'else'},{'card_art_sha256':'other'},{'same_card_association_verified':False},{'verified':False},{'trait_evidence_id':None},{'cost_evidence_id':None}):self.assertEqual(self.c(**kw),set())
 def test_unknown_duplicate_variable_and_missing_price(self):
  for kw in ({'printed_traits':['HEARTSTEEL','HEARTSTEEL']},{'printed_traits':['HEARTSTEEL','fake']},{'printed_traits':['HEARTSTEEL','콜라보']},{'printed_traits':['HEARTSTEEL']},{'printed_cost':None},{'printed_cost':True}):self.assertEqual(self.c(**kw),set())
 def test_fuse_does_not_override_or_break_tie(self):
  self.assertEqual(fuse({'canonical_id':'a','ranked':[('a',.9)]},{'b'}),('a','art'))
  for c in ({'a','b'},{'b'},set()):self.assertIsNone(fuse({'canonical_id':None,'ranked':[('a',.4)]},c)[0])
  self.assertEqual(fuse({'canonical_id':None,'ranked':[('a',.4)]},{'a'}),('a','trait_cost_art_agreement'))
if __name__=='__main__':unittest.main()
