import json,unittest
from pathlib import Path
from plan import build
class TestPlan(unittest.TestCase):
 def test_release(self):
  self.assertEqual(build(),json.loads(Path(__file__).with_name("cohort-budget.json").read_text()))
 def test_nested(self):
  old={}
  for ns,s in build()["stages"].items():
   n=int(ns); self.assertEqual(sum(s["minimum_creator_groups_by_role"].values()),s["min_creator_groups"])
   for k,counts in s["marginal_game_quotas"].items():
    self.assertEqual(sum(counts.values()),n)
    for t,count in counts.items(): self.assertGreaterEqual(count,old.get((k,t),0));old[(k,t)]=count
   roles=s['marginal_game_quotas']['role'];self.assertGreaterEqual(sum(s['double_coded'].values()),sum(v for k,v in roles.items() if k!='train'))
   self.assertEqual(s['marginal_game_quotas']['patch']['sealed_unseen_forward_builds'],roles['sealed_forward'])
 def test_budget(self):
  for n,s in build()['stages'].items():
   b=s['budget_assumptions_and_results'];self.assertEqual(b['working_plus_one_full_backup_GB'],2*b['one_working_copy_GB'])
   self.assertAlmostEqual(b['primary_raw_GB_8Mbps'],int(n)*2.1)
 def test_outputs(self):
  self.assertEqual(sum(build()['train_window_allocation_per_100'].values()),100)
  self.assertEqual(sum(build()['after_1000']['split'].values()),250)
if __name__=='__main__': unittest.main()
