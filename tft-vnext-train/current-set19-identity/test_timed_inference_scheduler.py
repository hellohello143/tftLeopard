import json,tempfile,unittest
from pathlib import Path
from PIL import Image,PngImagePlugin
from timed_inference_scheduler import TimedInferenceScheduler,Policy,SCHEMA,sha
class Fixture:
 def __init__(self,base):
  self.base=Path(base);a=self.base/'asset.json';a.write_text('{"fixture":"generated raster sequence"}');self.asset={'file':a.name,'sha256':sha(a.read_bytes()),'kind':'generated_fixture_sequence'};self.rows=[]
 def add(self,im,t,*,meta=None,scene='one',camera='camA',view='own',phase='planning',context=True,continuity='clear',reviewed_roi=True,critical_roi=(0,0,8,8),same_file=None):
  n=len(self.rows);frame=f'f{n}';p=self.base/(same_file or frame+'.png')
  if not same_file:
   kwargs={}
   if meta is not None:md=PngImagePlugin.PngInfo();md.add_text('fixture',meta);kwargs['pnginfo']=md
   im.save(p,**kwargs)
  r={'frame_id':frame,'source_sha256':sha(p.read_bytes()),'file':p.name,'pts':t,'time_base':[1,1000],'timestamp_reviewed':True,'timestamp_reviewer_id':'fixture','frame_size':list(im.size),'context':{'segment_id':scene,'camera_id':camera,'view':view,'phase':phase,'reviewed':context,'reviewer_id':'fixture'},'critical_roi_layout_reviewed':reviewed_roi,'critical_rois':[]}
  if critical_roi is not None:r['critical_rois']=[{'roi_id':'critical','bbox_xyxy_px':list(critical_roi),'rgb_sha256':sha(im.crop(critical_roi).convert('RGB').tobytes())}]
  if self.rows:
   prev=self.rows[-1];r['interval']={'previous_frame_id':prev['frame_id'],'previous_source_sha256':prev['source_sha256'],'reviewed':continuity!='unknown','reviewer_id':'fixture','state':continuity,'camera_cut':continuity=='cut'}
  self.rows.append(r);return r
 def scheduler(self,policy=Policy()):
  p=self.base/'index.json';p.write_text(json.dumps({'schema_version':SCHEMA,'asset_sha256':self.asset['sha256'],'basis':'generated_fixture_pts','rows':self.rows}));idx={'file':p.name,'sha256':sha(p.read_bytes())};return TimedInferenceScheduler(self.base,self.asset,idx,policy)
 def confirm(self,s,d,**mutations):
  p=self.base/(d['frame_id']+'.inference.json');record={k:d[k]for k in ('frame_id','source_sha256','raster_rgb_sha256','timestamp_index_sha256')};record.update(inference_completed=True);record.update(mutations);p.write_text(json.dumps(record));s.confirm_inference(d['frame_id'],{'file':p.name,'sha256':sha(p.read_bytes())})
class TestScheduler(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.f=Fixture(self.tmp.name);self.im=Image.new('RGB',(40,32),(60,70,80))
 def tearDown(self):self.tmp.cleanup()
 def test_exact_source_and_decoded_rgb_repeats_only_reference(self):
  self.f.add(self.im,0);self.f.add(self.im,50,same_file='f0.png');self.f.add(self.im,100,meta='other encoder metadata');s=self.f.scheduler();d=s.step('f0');self.assertEqual(d['decision'],'run_inference');self.f.confirm(s,d)
  a=s.step('f1');b=s.step('f2');self.assertEqual(a['reason'],'exact_source_bytes_repeat');self.assertEqual(b['reason'],'exact_decoded_rgb_repeat');self.assertEqual(a['anchor_reference']['frame_id'],'f0');self.assertNotEqual(b['source_sha256'],b['anchor_reference']['source_sha256']);self.assertIsNone(b['canonical_identity']);self.assertFalse(b['assignment_verified']);self.assertEqual(b['current_observation_status'],'not_produced_by_scheduler')
 def test_force_refresh_and_time_gap(self):
  for t in (0,250,500,750,1000,1400):self.f.add(self.im,t)
  s=self.f.scheduler();self.f.confirm(s,s.step('f0'))
  for i in (1,2,3):self.assertEqual(s.step(f'f{i}')['decision'],'skip_exact_repeat')
  a=s.step('f4');self.assertEqual(a['reason'],'periodic_refresh_due');self.f.confirm(s,a)
  a=s.step('f5');self.assertEqual(a['reason'],'adjacent_time_gap');self.assertTrue(a['reset'])
 def test_cut_scene_unknown_and_unreviewed_context(self):
  self.f.add(self.im,0);self.f.add(self.im,30,continuity='cut');self.f.add(self.im,60,scene='two');self.f.add(self.im,90,scene='two',context=False);self.f.add(self.im,120,scene='two',context=True)
  s=self.f.scheduler();self.f.confirm(s,s.step('f0'))
  for i,reason in ((1,'cut_or_continuity_unverified'),(2,'scene_context_changed'),(3,'scene_context_unknown'),(4,'scene_context_unknown')):
   d=s.step(f'f{i}');self.assertEqual(d['reason'],reason);self.assertTrue(d['reset']);self.f.confirm(s,d)
 def test_similarity_anchor_not_previous_and_critical_pixel(self):
  self.f.add(self.im,0)
  one=self.im.copy();one.putpixel((20,20),(61,71,81));self.f.add(one,30)
  two=self.im.copy();two.putpixel((21,20),(61,71,81));self.f.add(two,60)
  critical=two.copy();critical.putpixel((1,1),(61,70,80));self.f.add(critical,90)
  s=self.f.scheduler(Policy(allow_similarity_deferral=True));self.f.confirm(s,s.step('f0'))
  a=s.step('f1');self.assertEqual(a['decision'],'defer_similar_frame');self.assertIsNone(a['anchor_reference'])
  b=s.step('f2');self.assertEqual(b['decision'],'defer_similar_frame');self.assertEqual(a['difference'],b['difference'])
  c=s.step('f3');self.assertEqual(c['reason'],'critical_roi_changed');self.assertEqual(c['decision'],'run_inference')
 def test_default_and_unreviewed_critical_rois(self):
  self.f.add(self.im,0);x=self.im.copy();x.putpixel((20,20),(61,70,80));self.f.add(x,30,reviewed_roi=False)
  s=self.f.scheduler();self.f.confirm(s,s.step('f0'));self.assertEqual(s.step('f1')['reason'],'nonidentical_raster')
  s=self.f.scheduler(Policy(allow_similarity_deferral=True));self.f.confirm(s,s.step('f0'));self.assertEqual(s.step('f1')['reason'],'critical_roi_coverage_unreviewed')
 def test_large_visual_change_or_roi_shape_change(self):
  self.f.add(self.im,0);x=self.im.copy();x.paste((200,200,200),(16,16,32,32));self.f.add(x,30);self.f.add(x,60,critical_roi=(0,0,9,9))
  s=self.f.scheduler(Policy(allow_similarity_deferral=True));self.f.confirm(s,s.step('f0'));d=s.step('f1');self.assertEqual(d['reason'],'native_visual_change');self.f.confirm(s,d);self.assertEqual(s.step('f2')['reason'],'critical_roi_layout_changed')
 def test_failed_and_unconfirmed_inference(self):
  for t in (0,30,60):self.f.add(self.im,t)
  s=self.f.scheduler();d=s.step('f0');
  with self.assertRaises(ValueError):self.f.confirm(s,d,source_sha256='0'*64)
  d=s.step('f1');self.assertEqual(d['reason'],'prior_inference_not_confirmed');s.fail_inference('f1');self.assertEqual(s.step('f2')['reason'],'no_confirmed_inference_anchor')
 def test_index_order_and_hash_tamper(self):
  self.f.add(self.im,0);self.f.add(self.im,30);s=self.f.scheduler()
  with self.assertRaises(ValueError):s.step('f1')
  (self.f.base/'f0.png').write_text('tampered')
  with self.assertRaises(ValueError):s.step('f0')
 def test_duplicate_time_rejected(self):
  self.f.add(self.im,0);self.f.add(self.im,0)
  with self.assertRaises(ValueError):self.f.scheduler()
 def test_critical_roi_hash_tamper(self):
  self.f.add(self.im,0)['critical_rois'][0]['rgb_sha256']='0'*64;s=self.f.scheduler()
  with self.assertRaises(ValueError):s.step('f0')
if __name__=='__main__':unittest.main()
