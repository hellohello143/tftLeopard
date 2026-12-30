import unittest
from plan_reviews import plan
class TestReviewPlan(unittest.TestCase):
 def test_group_and_duplicate_fail_closed(self):
  meta={'source_id':'fixture','source_version':'1'}
  ims=[]
  for n in range(5):
   ims.append(dict(record_id=str(n),sha256='same' if n<2 else str(n),source_split='train',verified_image=True,width=1920,height=1080,match_id='m' if n==4 else None,rights_verified=False))
  report={'metadata':meta,'images':ims,'boxes':[]};p=plan(report,10,2)
  self.assertEqual(p['candidate_unique_images'],4);self.assertEqual(len(p['review_tasks']),3)
  self.assertTrue(all(not x['production_eligible'] and not x['training_eligible'] for x in p['review_tasks']))
  self.assertEqual(p,plan(report,10,2))
if __name__=='__main__':unittest.main()
