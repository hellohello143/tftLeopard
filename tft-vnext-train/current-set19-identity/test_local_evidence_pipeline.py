import copy,json,tempfile,unittest,subprocess,sys,os
from pathlib import Path
from local_evidence_pipeline import run,merge_atlas,base_atlas,sha
from evaluate_local_evidence_pipeline import fixture,save_ref
class Tests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.cfg=fixture(self.base)
 def tearDown(self):self.tmp.cleanup()
 def invoke(self,cfg,name='out'):
  ref=save_ref(self.base,'config.json',cfg);return run(self.base,ref,self.base/name)
 def test_config_hash_or_scope_reject(self):
  r=save_ref(self.base,'config.json',self.cfg)
  with self.assertRaises(ValueError):run(self.base,r|{'sha256':'0'*64},self.base/'out')
  c=copy.deepcopy(self.cfg);c['source_scope']='unverified_web_preview'
  with self.assertRaises(ValueError):self.invoke(c)
  self.assertFalse((self.base/'out').exists())
 def test_sequence_route_mixed_reject(self):
  c=copy.deepcopy(self.cfg);c['frames'][1]['shop_mode']='all_prices'
  with self.assertRaises(ValueError):self.invoke(c)
  self.assertFalse((self.base/'out').exists())
 def test_replay_scope_wrong_reject(self):
  c=copy.deepcopy(self.cfg);r=json.loads((self.base/'replay.json').read_text());r['asset']['kind']='user_provided_video';c['replay_manifest']=save_ref(self.base,'replay-bad.json',r)
  with self.assertRaises(ValueError):self.invoke(c)
 def test_output_existing_refuse_and_no_partial_on_validation(self):
  out=self.base/'out';out.mkdir();(out/'keep').write_text('unchanged')
  with self.assertRaises(FileExistsError):self.invoke(self.cfg)
  self.assertEqual((out/'keep').read_text(),'unchanged')
 def test_packet_tamper_marks_incomplete_no_summary(self):
  c=copy.deepcopy(self.cfg);p=json.loads((self.base/'packet.json').read_text());p['header']['visible_pip_count']=4;c['frames'][0]['display_packet']=save_ref(self.base,'packet-tampered.json',p)
  with self.assertRaises(ValueError):self.invoke(c)
  self.assertTrue((self.base/'out'/'INCOMPLETE').exists());self.assertFalse((self.base/'out'/'summary.json').exists())
 def test_merge_no_duplicate_rows_and_metadata_conflict(self):
  s={'sha256':'1'*64,'group_key':'fixture','native_size':[100,80]};a=base_atlas(s,False);d=merge_atlas([a,a],False,'generated');self.assertEqual(len(d['stills']),1)
  b=base_atlas(s|{'group_key':'other'},False)
  with self.assertRaises(ValueError):merge_atlas([a,b],False,'generated')
 def test_cli_literal_local_private_scope_and_sealed_db(self):
  c=copy.deepcopy(self.cfg);c['source_scope']='authorized_local_private_analysis';c['frames']=[c['frames'][3]];c['sequence']=None;c['replay_manifest']=None;ref=save_ref(self.base,'private-input.json',c);out=self.base/'private-out';p=Path(__file__).with_name('local_evidence_pipeline.py');raw=subprocess.check_output([sys.executable,str(p),'--base',str(self.base),'--config',str(self.base/ref['file']),'--config-sha256',ref['sha256'],'--out',str(out)],text=True);summary=json.loads(raw);self.assertEqual(summary['actual_candidate_executions'],{});self.assertEqual(summary['source_scope'],'authorized_local_private_analysis')
  from still_store import read_db
  with self.assertRaises(ValueError):read_db(out/'atlas-stills.sqlite')
  d=read_db(out/'atlas-stills.sqlite',private=True);self.assertEqual(d['stills'][0]['image_kind'],'unknown');self.assertFalse(d['source_policy'][0]['training_allowed']);self.assertFalse(d['source_policy'][0]['redistribute_allowed']);self.assertFalse(d['source_policy'][0]['media_embedded']);self.assertEqual(os.stat(out/'observations.json').st_mode&0o777,0o600)
 def test_actual_fixture_output_skipped_current_unknown(self):
  s=self.invoke(self.cfg);out=self.base/'out';self.assertFalse((out/'INCOMPLETE').exists());self.assertEqual(s['actual_candidate_executions'],{'shop':2,'panel':1});d=json.loads((out/'observations.json').read_text());r=d['observations'][1];self.assertIsNone(r['modules']['shop']['result']);self.assertEqual(r['timed_shop_schedule']['decision'],'skip_exact_repeat');r0=d['observations'][0]['timed_shop_schedule'];p=out/r0['confirmed_actual_shop_artifact_file'];self.assertEqual(sha(p.read_bytes()),r0['confirmed_actual_shop_artifact_sha256']);self.assertIsNone(d['observations'][3]['source']['timing'])
if __name__=='__main__':unittest.main()
