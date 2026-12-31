import json,unittest
from bench import HERE,index_info,occupancy,literals,metrics
class Contract(unittest.TestCase):
 def test_frozen_questions_and_actual_counts(self):
  e=json.loads((HERE/'EXPECTED.json').read_text());a=json.loads((HERE/'PUBLIC-AGGREGATE.json').read_text())
  self.assertEqual(set(e['questions']),set(a['per_question_pass_repetitions']))
  self.assertEqual(e['query_count']*e['repetitions'],a['typed_invocations_passed'])
  self.assertEqual(a['all_unique_questions_passed'],19)
 def test_raw_unknown_index_does_not_create_blank_slots(self):
  q={'absolute_slots_without_indexed_review':[1,2,3,4,5],'reviewed_slot_records':[{'absolute_slot_index':None,'fields':{'slot.occupied':{'status':'unknown','value':None},'printed-name':{'status':'unknown'},'printed-price':{'status':'unknown'},'shop.identity':{'status':'unknown'}}}]}
  self.assertEqual(index_info(q,True),{'indexed':[],'unindexed':1,'unreviewed':[1,2,3,4,5]})
  self.assertEqual(occupancy(q),{'occupied':0,'empty':0,'unknown':1})
  self.assertEqual(literals(q),{'name_literals':0,'price_literals':0,'canonical_unknown':1})
 def test_timing_nearest_rank(self):
  self.assertEqual(metrics([1,2,3])['p95_nearest_rank_ms'],3)
  self.assertEqual(metrics([2,4])['p50_ms'],3)
 def test_typed_boolean_distinct_from_int(self):
  self.assertNotEqual(json.dumps({'answer':False},sort_keys=True),json.dumps({'answer':0},sort_keys=True))
