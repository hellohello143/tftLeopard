import tempfile,unittest,json
from pathlib import Path
from types import SimpleNamespace
from PIL import Image
from shop_source_evidence import NativeShopRouter,atlas_export,sha
def mock_frame(im,all_prices=False):
 w,h=im.size;slots=[];rows=[]
 for i in range(5):
  left=10+i*20;art=[left,10,left+18,24];name=[left,24,left+14,28];price=[left+14,24,left+18,28];icons=[[left,20,left+4,22],[left,22,left+4,24]]
  slots.append({'slot':i,'art':art,'name':name,'price':price,'icons':icons})
  rows.append({'slot':i,'canonical_id':None,'fused':'DA_19_Ahri' if i==0 else None,'price':4 if i==0 and all_prices else None,'price_status':'attempted_read' if i==0 and all_prices else 'attempted_abstain' if all_prices else 'not_attempted_identity_only'})
 return {'geometry':{'status':'localized_profile_candidate','slots':slots},'slots':rows,'total_ms':1.0}
class TestSourceAdapter(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'fixture.png'
  self.runner=object.__new__(NativeShopRouter);self.runner.low=SimpleNamespace(frame=mock_frame);self.runner.high=mock_frame
 def tearDown(self):self.tmp.cleanup()
 def run_size(self,size,**kw):
  Image.new('RGB',size,(45,70,94)).save(self.path);return self.runner.run(self.path,sha(self.path.read_bytes()),group_key='generated-fixture',locator='fixture-local',**kw)
 def test_native_640_candidates_and_atlas(self):
  r=self.run_size((640,360));s=r['slots'][0];self.assertEqual(s['identity_candidate'],'DA_19_Ahri');self.assertIsNone(s['canonical_id']);self.assertEqual(s['price_status'],'not_attempted_identity_only');self.assertIsNone(s['price_candidate']);self.assertEqual(s['occupancy'],'unknown')
  a=atlas_export(r,self.path,private=False);claims=a['claims'];self.assertTrue(all(c['status']=='unknown' and c['value'] is None for c in claims));self.assertTrue(any(x['value']=='DA_19_Ahri' for x in a['candidates']));self.assertFalse(any(c['field']=='economy.gold' for c in claims))
 def test_native_1280_price_and_abstain(self):
  r=self.run_size((1280,720),all_prices=True);self.assertEqual(r['slots'][0]['price_candidate'],4);self.assertEqual(r['slots'][1]['price_status'],'attempted_abstain')
  a=atlas_export(r,self.path,private=False);self.assertTrue(any(x['value']=='4' for x in a['candidates']));self.assertTrue(all(c['status']=='unknown' for c in a['claims']))
 def test_unsupported_and_windowed(self):
  for r in (self.run_size((960,540)),self.run_size((640,360),layout_hint='unsupported_windowed'),self.run_size((640,360),viewport=[0,0,640,340])):
   self.assertTrue(r['layout_status'].startswith('unsupported'));self.assertTrue(all(s['geometry'] is None and s['occupancy']=='unknown' and s['price_candidate'] is None for s in r['slots']))
  a=atlas_export(r,self.path,private=False);self.assertEqual(len(a['candidates']),0)
 def test_sha_mismatch(self):
  self.run_size((640,360))
  with self.assertRaises(ValueError):self.runner.run(self.path,'0'*64,group_key='g',locator='fixture')
 def test_roi_and_canonical_mutation_rejected(self):
  r=self.run_size((640,360));r['slots'][0]['geometry']['art']['roi_sha256']='0'*64
  with self.assertRaises(ValueError):atlas_export(r,self.path,private=False)
  r=self.run_size((640,360));r['slots'][0]['canonical_id']='DA_19_Ahri'
  with self.assertRaises(ValueError):atlas_export(r,self.path,private=False)
if __name__=='__main__':unittest.main()
