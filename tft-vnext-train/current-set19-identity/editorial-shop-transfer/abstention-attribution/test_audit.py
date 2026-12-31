import unittest
from audit import art_reasons,price_reason,read,HERE
class TestTrace(unittest.TestCase):
 def test_score_margin_distinct(self):
  t={'score':.7,'margin':.1};ids={'a','b','c','d'}
  p={'ranked':[('a',.5),('b',.2),('c',.15)],'canonical_id':None,'similarity':.5,'margin':.3}
  self.assertEqual(art_reasons(p,'a',t,ids),('score_only','top1'))
  p['margin']=.05
  self.assertEqual(art_reasons(p,'d',t,ids),('score_and_margin','outside_top3'))
 def test_unavailable_not_guessed(self):
  p={'ranked':[('a',.5)],'canonical_id':None,'similarity':.5,'margin':.1}
  self.assertEqual(art_reasons(p,'b',{}, {'a'}),('truth_not_in_asset_bank','unavailable'))
  self.assertEqual(art_reasons(None,'a',{}, {'a'}),('unsupported_crop','unavailable'))
 def test_price_observation_separation(self):
  for obs,want in [([], 'brightness_guard_before_reader'),([''], 'reader_no_token'),(['10'],'reader_numeric_but_outside_single_valid_digit'),(['x'],'reader_other_invalid_complete_token')]:
   self.assertEqual(price_reason(None,obs,3,True),want)
  self.assertEqual(price_reason(3,['3'],3,True),'accepted_correct')
 def test_existing_aggregate_parity(self):
  d=read(HERE/'PUBLIC-AGGREGATE.json');self.assertTrue(d['all_20_slot_prior_score_exact_parity'])
  self.assertEqual(sum(d['name_branch_reasons'].values()),12)
  self.assertEqual(sum(d['price_branch_reasons'].values()),13)
  self.assertEqual(sum(d['name_abstentions_by_truth_rank'].values()),6)
