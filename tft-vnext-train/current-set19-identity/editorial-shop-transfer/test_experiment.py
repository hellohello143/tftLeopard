import unittest
from experiment import center_inside,oracle_box,score
class ContractTests(unittest.TestCase):
 def test_oracle_does_not_extend_an_adjacent_card(self):
  self.assertIsNone(oracle_box((0,0,50,80),(2,1,126,73),(1024,576)))
  self.assertEqual(oracle_box((10,10,115,90),(2,1,126,73),(1024,576)),(12,11,111,68))
 def test_source_coordinate_and_half_open_boundary(self):
  self.assertTrue(center_inside((4,5,6,7),(8,9,10,10),1.6))
  self.assertFalse(center_inside((4,5,6,7),(0,0,8,20),1.6))
  self.assertFalse(center_inside(None,(1,1,3,3)))
 def test_wrong_grounding_cannot_get_joint_grounded_credit(self):
  out=score([('visible_occupied','a',1,{'name':'a','price':1},True,False)])['totals']
  self.assertEqual((out['name_grounded_exact'],out['price_grounded_exact'],out['pair_exact'],out['pair_grounded_exact']),(1,0,1,0))
 def test_abstention_denominator_and_unscorable_candidates(self):
  out=score([('partial',None,2,{'name':'x'},True,True),('hidden',None,None,{'price':3},True,True),('visible_empty',None,None,{'name':'x'},True,True),('visible_occupied','a',1,{'name':'x'},True,True)])
  self.assertEqual(out['totals']['name_opportunities'],1)
  self.assertEqual(out['totals']['name_wrong'],1)
  self.assertEqual(out['totals']['price_withheld'],2)
  for status,k in [('partial','name'),('hidden','price'),('visible_empty','name')]:self.assertEqual(out['by_review_status'][status][k+'_emitted_unscorable'],1)
 def test_aggregate_consistency(self):
  from experiment import read,HERE
  d=read(HERE/'PUBLIC-AGGREGATE.json')
  for arm in d['metrics'].values():
   self.assertEqual(sum(row['slots'] for row in arm['by_review_status'].values()),20)
   for k,n in [('name',12),('price',13)]:
    r=arm['totals'];self.assertEqual(sum(r[k+'_'+z] for z in ('exact','wrong','withheld')),n)
    self.assertLessEqual(r[k+'_grounded_exact'],r[k+'_exact'])
