import unittest
from panel_conditioned_body_rank import unique_query,rank_local_bodies,corroborate_group
class Tests(unittest.TestCase):
 def test_alias_unique_and_ambiguous(self):
  a={'a':{'en_US':'Akali'},'b':{'en_US':'Akali'},'q':{'pt_BR':'Qiyana'}}
  self.assertIsNone(unique_query(a,'en_US','Akali'));self.assertEqual(unique_query(a,'pt_BR','Qiyana'),'q')
 def test_target_conditioned_rank_vs_class_top1(self):
  r=rank_local_bodies([[4,5,0,1],[1,3,4,5]],['target','b','c','d'],['body1','body2'],'target')
  self.assertEqual(r['ranked_body_hypotheses'][0]['observation_id'],'body1');self.assertEqual(r['ranked_body_hypotheses'][0]['target_within_crop_rank'],2);self.assertEqual(r['strict_unique_shape_leader'],'body1');self.assertFalse(r['association_verified'])
 def test_equal_rank_tie_not_unique_despite_margin(self):
  r=rank_local_bodies([[4,5,0],[1,6,0]],['target','b','c'],['a','b'],'target');self.assertIsNone(r['strict_unique_shape_leader'])
 def test_two_cues_and_completeness_required(self):
  shape={'strict_unique_shape_leader':'a'};item={'spatial_candidate_id':'a','status':'unconfirmed_group_appearance_hypothesis','association_verified':False}
  self.assertIsNone(corroborate_group(shape,item)['candidate_body_observation_id'])
  r=corroborate_group(shape,item,body_competitor_set_complete_reviewed=True,item_competitor_set_complete_reviewed=True)
  self.assertEqual(r['candidate_body_observation_id'],'a');self.assertFalse(r['association_verified']);self.assertIsNone(r['canonical_identity'])
  self.assertIsNone(corroborate_group(shape,item|{'spatial_candidate_id':'b'},body_competitor_set_complete_reviewed=True,item_competitor_set_complete_reviewed=True)['candidate_body_observation_id'])
if __name__=='__main__':unittest.main()
