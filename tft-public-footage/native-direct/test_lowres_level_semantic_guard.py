"""Generated parser-only safety tests. No model weights or source media."""
import unittest
from lowres_level_semantic_guard_v2 import parse_label
class SemanticGuardTest(unittest.TestCase):
    def test_exact_supported(self):
        for a,v in [('Lvl. 5',5),('LVL11',11),('LEVEL 10',10),('等級 8',8),('等级6',6),('Nível 9',9),('Ｎｉｖｅｌ ７',7),('Stufe 4',4),('Niv. 2',2)]:
            with self.subTest(a=a): self.assertEqual(parse_label(a)[1],v)
    def test_reject_numeric_rank_fraction_unsupported(self):
        for a in ['5','0','12','Lv 0','Lvl12','Lvl 5/9','Lvl.5/9','HP6','XP 5','L. 5','Rank 5','Level 5 extra','PlayerLvl5','Lvl 5 Lvl 9','級 5','級別5','レベル5','레벨 5','Уровень5','Level 05']:
            with self.subTest(a=a): self.assertIsNone(parse_label(a))
if __name__=='__main__':unittest.main()
