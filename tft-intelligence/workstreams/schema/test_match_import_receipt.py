"""Generated local Match-V1 receipt and terminal metadata contract tests."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from match_import import convert,make_receipt,digest
from checks import Invalid
HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def fixture(self,match='PRIVATE_MATCH',version='2'):
  return {'metadata':{'match_id':match,'data_version':version,'participants':['SECRET_PUUID']},'info':{'game_version':'fixture.20','game_datetime':1700000000123,'game_length':0,'tft_set_core_name':'FixtureSet','tft_set_number':17,'queue_id':1090,'participants':[{'puuid':'SECRET_PUUID','riotIdGameName':'SECRET_NAME','placement':1,'gold_left':0,'level':None,'augments':[],'traits':None,'units':[{'character_id':'fixture-unit','itemNames':[],'items':None}]}]}}
 def write(self,name,obj):p=self.base/name;p.write_text(json.dumps(obj));return p
 def receipt(self,p,region='americas',rights='own'):
  return self.write(p.stem+'-receipt.json',make_receipt(digest(p.read_bytes()),region,rights,'2026-12-30T10:20:30Z'))
 def facts(self,d):return {x['field']:x for x in d['facts']}
 def test_optional_receipt_mode_and_terminal_clock_separate(self):
  p=self.write('match.json',self.fixture());r=self.receipt(p);d=convert([p],'own','generated fixture',True,receipts=[r],terminal_metadata=True,require_receipts=True);f=self.facts(d)
  self.assertEqual(f['match.game_datetime_unix_ms']['value'],1700000000123);self.assertIn('not game/frame time',f['match.game_datetime_unix_ms']['note']);self.assertEqual(f['match.receipt_routing_region']['value'],'americas');self.assertEqual(f['match.receipt_provider']['mode'],'annotated');self.assertIs(f['match.receipt_provider_authentication_verified']['value'],False);self.assertEqual(f['match.receipt_payload_sha256']['value'],digest(p.read_bytes()));self.assertEqual(f['match.duration_seconds']['value'],0)
  self.assertTrue(all(x['access']=='retrospective'and x['start_ms']is None and x['end_ms']is None and x['available_ms']is None and x['pov_id']is None for x in d['facts']));self.assertEqual(d['events'],[]);self.assertEqual(d['segments'],[]);raw=json.dumps(d);self.assertNotIn('SECRET_PUUID',raw);self.assertNotIn('SECRET_NAME',raw);self.assertNotIn('PRIVATE_MATCH',raw)
 def test_presence_missing_null_zero_empty(self):
  p=self.write('match.json',self.fixture());d=convert([p],'own','generated fixture',True,terminal_metadata=True);f=self.facts(d)
  self.assertEqual(f['economy.final_gold']['value'],0);self.assertEqual(f['economy.final_gold']['status'],'known');self.assertIn('presence=present',f['economy.final_gold']['note']);self.assertIsNone(f['player.final_level']['value']);self.assertIn('presence=explicit_null',f['player.final_level']['note']);self.assertIn('presence=missing',f['player.last_round_raw']['note']);self.assertEqual(f['terminal.augments_count']['value'],0);self.assertIn('presence=explicit_null',f['terminal.traits_count']['note']);self.assertEqual(f['unit.reported_itemNames']['value'],[]);self.assertIsNone(f['unit.reported_items']['value'])
 def test_invalid_or_unknown_data_version_rejected(self):
  for i,v in enumerate(('', 'unknown',None,0,True,'01','2.0')):
   p=self.write(f'm{i}.json',self.fixture(version=v))
   with self.assertRaises(Invalid):convert([p],'own','generated fixture',True)
 def test_unknown_positive_schema_quarantines_values_and_patch_join(self):
  a=self.write('future-a.json',self.fixture('future-A','99999'));b=self.write('future-b.json',self.fixture('future-B','99999'));d=convert([a,b],'own','fixture',True,terminal_metadata=True);f=self.facts(d);self.assertEqual(f['match.api_data_version']['value'],'99999');self.assertEqual(f['match.api_data_version_support']['value'],'unknown_numeric_schema_quarantined');self.assertIsNone(f['outcome.placement']['value']);self.assertNotIn('economy.final_gold',f);self.assertNotIn('terminal.units_count',f);self.assertEqual(len({g['patch_id']for g in d['games']}),2);self.assertFalse(any(x['kind']=='unit'for x in d['entities']))
 def test_placeholder_version_isolated_even_with_other_facets(self):
  a=self.fixture('placeholder-A');b=self.fixture('placeholder-B');a['info']['game_version']=b['info']['game_version']='?.?.?.?';paths=[self.write('ph-a.json',a),self.write('ph-b.json',b)];d=convert(paths,'own','fixture',True,terminal_metadata=True);f=self.facts(d);self.assertEqual(len({x['patch_id']for x in d['games']}),2);self.assertEqual(f['match.game_version_raw']['value'],'?.?.?.?');self.assertEqual(f['match.game_version_validity']['value'],'unknown_or_placeholder');self.assertTrue(all(x['game_version']=='unknown'for x in d['patches']))
 def test_invalid_date_and_queue_rejected(self):
  for i,(k,value)in enumerate((('game_datetime',1700000000),('game_datetime','2026-12-30'),('game_datetime',True),('queue_id','unknown'),('tft_set_core_name',''))):
   d=self.fixture();d['info'][k]=value;p=self.write(f'm{i}.json',d)
   with self.assertRaises(Invalid):convert([p],'own','generated fixture',True,terminal_metadata=True)
 def test_patch_key_no_cross_version_core_queue_aliases(self):
  a=self.fixture('A','1');b=self.fixture('B','2');c=self.fixture('C','2');c['info']['tft_set_number']=18;d=self.fixture('D','2');d['info'].pop('queue_id');e=self.fixture('E','2');e['info'].pop('queue_id');paths=[self.write(f'{i}.json',x)for i,x in enumerate((a,b,c,d,e))];out=convert(paths,'own','fixture',True,terminal_metadata=True);self.assertEqual(len({g['patch_id']for g in out['games']}),5);self.assertEqual(sum(x['kind']=='unit'for x in out['entities']),4)
 def test_regions_distinct_and_receipt_not_required_by_default(self):
  a=self.write('a.json',self.fixture('A'));b=self.write('b.json',self.fixture('B'));ra=self.receipt(a,'americas');rb=self.receipt(b,'europe');d=convert([a,b],'own','fixture',True,receipts=[ra,rb]);self.assertEqual(len({g['patch_id']for g in d['games']}),2);self.assertEqual(len(d['sources']),4)
  old=convert([a],'own','fixture',True);self.assertNotIn('match.receipt_provider',self.facts(old));self.assertNotIn('match.game_datetime_unix_ms',self.facts(old))
 def test_receipt_mutations_or_missing_or_orphan_rejected(self):
  a=self.write('a.json',self.fixture('A'));r=self.receipt(a);doc=json.loads(r.read_text());bad=copy.deepcopy(doc);bad['routing_region']='europe';other=self.write('tamper.json',bad)
  with self.assertRaises(Invalid):convert([a],'own','fixture',True,receipts=[other])
  bad=copy.deepcopy(doc);bad['api_key']='secret';other=self.write('extra.json',bad)
  with self.assertRaises(Invalid):convert([a],'own','fixture',True,receipts=[other])
  with self.assertRaises(Invalid):convert([a],'licensed','fixture',True,receipts=[r])
  with self.assertRaises(Invalid):convert([a],'own','fixture',True,require_receipts=True)
  with self.assertRaises(Invalid):convert([a],'own','fixture',True,receipts=[r,r])
  b=self.write('b.json',self.fixture('B'));with_orphan=self.receipt(b)
  with self.assertRaises(Invalid):convert([a],'own','fixture',True,receipts=[with_orphan])
 def test_cli_receipt_import_and_sealed_db(self):
  p=self.write('a.json',self.fixture());r=self.base/'receipt.json';release=self.base/'terminal.json';db=self.base/'terminal.sqlite'
  subprocess.check_call([sys.executable,str(HERE/'match_import.py'),'--input',str(p),'--region','asia','--rights','own','--out',str(r)],stdout=subprocess.DEVNULL)
  subprocess.check_call([sys.executable,str(HERE/'tftdb.py'),'import-match',str(p),'--rights','own','--rights-note','Self-authored fixture','--synthetic','--receipt',str(r),'--require-receipts','--terminal-metadata','--out',str(release)],stdout=subprocess.DEVNULL)
  subprocess.check_call([sys.executable,str(HERE/'tftdb.py'),'build',str(release),str(db)],stdout=subprocess.DEVNULL);subprocess.check_call([sys.executable,str(HERE/'tftdb.py'),'verify',str(db)],stdout=subprocess.DEVNULL);d=json.loads(release.read_text());self.assertEqual(self.facts(d)['match.receipt_routing_region']['value'],'asia');self.assertIn('presence=explicit_null',self.facts(d)['match.receipt_retrieved_at_utc']['note'])
if __name__=='__main__':unittest.main()
