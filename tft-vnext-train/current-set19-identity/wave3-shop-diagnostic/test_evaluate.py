import collections,unittest
from evaluate import observe,inside,iou,exact_alias
class TestMetric(unittest.TestCase):
 def test_unsupported_visible_is_miss_not_unknown(self):
  c=collections.Counter();observe(c,'price',2,None,False,True)
  self.assertEqual(c['price_known'],1);self.assertEqual(c['price_unsupported'],1);self.assertEqual(c['price_withheld'],0)
 def test_hidden_candidate_not_mislabeled_correct_or_wrong(self):
  c=collections.Counter();observe(c,'identity',None,'unit',False,False)
  self.assertEqual(c['identity_unscorable'],1);self.assertEqual(c['identity_unscorable_candidates'],1);self.assertEqual(c['identity_known'],0)
 def test_grounding_distinct(self):
  c=collections.Counter();observe(c,'identity','unit','unit',False,False)
  self.assertEqual(c['identity_exact'],1);self.assertEqual(c['identity_grounded_exact'],0)
 def test_roi(self):
  self.assertTrue(inside([2,2,4,4],[0,0,5,5]));self.assertFalse(inside([2,2,4,4],None));self.assertEqual(iou([0,0,5,5],[0,0,5,5]),1)
 def test_exact_alias_no_fuzzy(self):
  n=collections.defaultdict(set,{('en_US','name'):{'one'},('en_US','two'):{'one','two'}})
  self.assertEqual(exact_alias(n,'en_US','Name'),'one')
  self.assertIsNone(exact_alias(n,'en_US','two'));self.assertIsNone(exact_alias(n,'th_TH','Name'))
