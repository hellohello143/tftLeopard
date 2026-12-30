import unittest
from unittest.mock import patch
from types import SimpleNamespace
from PIL import Image
import numpy as np
from lazy_shop_transfer import LazyTransfer
class Matcher:
 def __init__(self,base=None):
  self.base=base
 def predict(self,*a):
  return {'canonical_id':self.base,'ranked':[('a',.72),('b',.69)],'similarity':.72,'margin':.03}
class Upper:
 def __init__(self,*a):pass
 def rank(self,*a):return ('b',.9,.09)
GEO={'status':'localized_profile_candidate','slots':[{'slot':0,'art':(1,1,3,3),'price':(3,1,5,3),'icons':[(1,1,2,2),(2,1,3,2)]}]}
class TestLazy(unittest.TestCase):
 def auto(self,base=None,prices=None,members=None):
  prices=prices or {'a':2,'b':3};members=members or ['a','b']
  idx=SimpleNamespace(traits={k:{'context_variable_or_progression':False,'canonically_associated_ids':members} for k in ('x','y')},prices=prices)
  return SimpleNamespace(matcher=Matcher(base),th={},ocr=object(),index=idx,keys=['x','y'],bank=np.eye(2))
 def run_case(self,auto,price=2,all_prices=False,icon_conflict=False):
  with patch('lazy_shop_transfer.UpperArt',Upper),patch('lazy_shop_transfer.locate_fast',return_value=GEO),patch('lazy_shop_transfer.query',side_effect=[np.array([1.,0.]),np.array([1.,0.]) if icon_conflict else np.array([0.,1.])]),patch('lazy_shop_transfer.read_price_views',return_value=price) as reader:
   t=LazyTransfer(auto);result=t.frame(Image.new('RGB',(640,360)),all_prices)
   return result['slots'][0],reader.call_count
 def test_confident_art_skips_price(self):
  r,n=self.run_case(self.auto(base='a'));self.assertEqual((r['fused'],r['price'],n),('a',None,0));self.assertEqual(r['price_status'],'not_attempted_identity_only')
 def test_all_prices_mode_preserves_attempt(self):
  r,n=self.run_case(self.auto(base='a'),all_prices=True);self.assertEqual((r['fused'],r['price'],n),('a',2,1))
 def test_unique_price_corroboration_necessary(self):
  r,n=self.run_case(self.auto());self.assertEqual((r['fused'],r['price'],n),('a',2,1));self.assertIsNone(r['canonical_id'])
  r,n=self.run_case(self.auto(),price=3);self.assertEqual((r['fused'],r['price'],n),(None,3,1))
 def test_ambiguous_price_never_matters(self):
  r,n=self.run_case(self.auto(prices={'a':2,'b':2}));self.assertEqual((r['fused'],r['price'],n),(None,None,0))
 def test_incompatible_icon_intersection_or_duplicate_never_calls(self):
  for auto,conflict in [(self.auto(members=['b']),False),(self.auto(),True)]:
   r,n=self.run_case(auto,icon_conflict=conflict);self.assertIsNone(r['fused']);self.assertEqual(n,0)
if __name__=='__main__':unittest.main()
