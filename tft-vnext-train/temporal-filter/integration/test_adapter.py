import json,sys,tempfile,unittest,subprocess,copy
from pathlib import Path
from atlas_adapter import adapt
ROOT=Path(__file__).resolve().parents[3]/'tft-intelligence'
V=ROOT/'workstreams/vision'; G='vision-fixture-grant-1'
class Adapter(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory()
  cls.addClassCleanup(cls.tmp.cleanup)
  demo=Path(cls.tmp.name)/'demo'
  subprocess.run([sys.executable,'-B',str(V/'replay_demo.py'),'--out',str(demo)],check=True,stdout=subprocess.DEVNULL)
  cls.db=demo/'registry.sqlite'
  cls.rel=json.loads((demo/'results/release.json').read_text())
  cls.raw=[json.loads(x) for x in (demo/'results/observations.jsonl').read_text().splitlines()]
 def packet(self,side=(),raw=None,fixtures=True):return adapt(ROOT,self.rel,self.raw if raw is None else raw,side,self.db,G,fixtures)
 def side(self,r,o,value):return dict(schema='vision-experimental-candidate/1',source_sha256=r['asset_sha256'],pts=r['pts'],time_base=r['time_base'],bbox_xyxy_px=o['bbox_xyxy_px'],roi_rgb_sha256=o['roi_rgb_sha256'],field=o['field'],value=value,status='experimental_candidate',raw_score=.99,probability=None,reason=None,model_artifacts={'test':'b'*64},review_only=True,available_ms=None,mode='retrospective',original_status=o['status'])
 def test_fixture(self):
  p=self.packet();self.assertEqual(len(p),len(self.raw));self.assertTrue(all(not x['model_eligible'] and x['availability_ms'] is None and not x['audit']['causal_output'] for x in p));self.assertTrue(any(v['visibility']=='hidden' for x in p for v in x['fields'].values()));self.assertTrue(any(x['audit']['reset'] for x in p))
 def test_conflict(self):
  r=self.raw[0];o=r['observations'][0];p=self.packet([self.side(r,o,'different')]);z=p[0]['fields'][o['field']];self.assertEqual(z['visibility'],'contradictory');self.assertIsNone(z['value']);self.assertEqual(len(z['candidates']),2)
 def test_hidden_sidecar(self):
  r,o=next((r,o) for r in self.raw for o in r['observations'] if o['reason']=='declared_occlusion');p=self.packet([self.side(r,o,'bad')]);z=next(x for x in p if x['pts']==r['pts'])['fields'][o['field']];self.assertEqual(z['visibility'],'hidden');self.assertEqual(z['candidates'],[])
 def test_future_sidecar_does_not_change_prefix(self):
  r,o=next((r,o) for r in reversed(self.raw) for o in r['observations'] if o['status']=='machine_candidate');base=self.packet();alt=self.packet([self.side(r,o,'new')]);n=next(i for i,x in enumerate(base) if x['pts']==r['pts']);self.assertEqual(base[:n],alt[:n])
 def test_unknown_never_empty_or_carry(self):
  p=self.packet()
  for x in p:
   for v in x['fields'].values():self.assertIsNone(v['value']);self.assertIsNone(v['available_ms'])
 def test_mismatch(self):
  r=self.raw[0];o=r['observations'][0];x=self.side(r,o,'different');x['roi_rgb_sha256']='c'*64
  with self.assertRaises(ValueError):self.packet([x])
 def test_partition(self):
  raw=copy.deepcopy(self.raw);raw[0]['source_class']='authorized_gameplay'
  with self.assertRaises(ValueError):self.packet(raw=raw)
 def test_no_fixture_flag(self):
  with self.assertRaises(ValueError):self.packet(fixtures=False)
 def test_typed_synthetic_is_separate(self):
  sys.path.insert(0,str(Path(__file__).resolve().parents[1]));from infer import verify_episode;from temporal import FeatureStream
  from simulate import episode
  e=episode('test',0);e.pop('gold');e.pop('events');verify_episode(e);s=FeatureStream('causal');s.transform(e['frames'][0]);
  with self.assertRaises(ValueError):s.transform(self.packet()[0])
if __name__=='__main__':unittest.main()
