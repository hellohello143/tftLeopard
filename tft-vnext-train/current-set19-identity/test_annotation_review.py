import copy,json,tempfile,unittest
from pathlib import Path
from PIL import Image,ImageDraw
from annotation_review import Session,SCHEMA,coverage,consensus,sha,write_exclusive
from timed_inference_scheduler import SCHEMA as TIME_SCHEMA
class Fixture:
 def __init__(self,base):
  self.base=Path(base);self.rows=[];self.im=Image.new('RGB',(100,80),(30,40,50));d=ImageDraw.Draw(self.im);d.rectangle((70,5,99,55),fill=(85,75,100));d.rectangle((10,35,29,60),fill=(200,100,50));d.rectangle((40,35,55,58),fill=(80,100,200));self.add('source',self.im,'creator','scene')
 def add(self,k,im,g,s,up=None,timing=None):
  p=self.base/(k+'.png');im.save(p);r={'source_id':k,'file':p.name,'sha256':sha(p.read_bytes()),'native_size':list(im.size),'group_key':g,'scene_key':s,'same_scene_upgrade_of':up,'timing':timing};self.rows.append(r);return r
 def session(self):
  p=self.base/'manifest.json';p.write_text(json.dumps({'schema_version':SCHEMA,'sources':self.rows}));return Session(self.base,p)
 def draft(self,which='a'):
  offset=0 if which=='a'else 1
  return {'panel':{'visibility':'visible','bbox_xyxy_px':[70,5,100,56],'name':{'visibility':'visible','bbox_xyxy_px':[72,12,97,19],'literal':'Example'}},'bodies':[{'body_id':which+'-body','role':'plausible_unit_body','visibility':'visible','bbox_xyxy_px':[10+offset,32,30+offset,61]},{'body_id':which+'-other','role':'avatar_like','visibility':'partial','bbox_xyxy_px':[40,33,57,59]}],'relation':{'status':'direct_visible_selection','body_id':which+'-body','evidence_bbox_xyxy_px':[9+offset,55,31+offset,63],'competing_target_unresolved':False,'note':'Generated example only'}}
 def save(self,s,k,d):
  p=self.base/(k+'.json');write_exclusive(p,s.review('source',k,d));return p
class Tests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.f=Fixture(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_exact_source_and_review_hashes(self):
  s=self.f.session();r=s.review('source','one',self.f.draft());p=r['panel'];self.assertEqual(p['crop_rgb_sha256'],sha(self.f.im.crop(p['bbox_xyxy_px']).tobytes()));self.assertIsNone(r['canonical_identity']);self.assertIsNone(r['source']['timing']);self.assertIsNone(r['owner'])
 def test_two_reviews_agreement_and_existing_contract(self):
  s=self.f.session();a=self.f.save(s,'reviewer-a',self.f.draft('a'));b=self.f.save(s,'reviewer-b',self.f.draft('b'));r=consensus(s,a,b)
  self.assertEqual(r['discrepancies'],[]);self.assertEqual(r['relation_consensus_status'],'direct_visible_selection');self.assertEqual(r['body_match_count'],2);self.assertFalse(r['competitor_set_complete_verified']);self.assertIsNone(r['canonical_identity']);self.assertEqual(r['palette_query_body_proposals'][1]['visual_role'],'uncertain_actor');self.assertEqual(r['palette_query_panel_review']['printed_name'],'Example')
  from selected_panel_evidence import export_selected_panel
  atlas,graph=export_selected_panel(self.f.base/'source.png',self.f.rows[0]['sha256'],r['selected_panel_evidence_record'],locator='generated-source',group_key='creator',private=True)
  self.assertEqual(len(graph['reviewed_associations']),1);self.assertIsNone(graph['canonical_identity']);self.assertFalse(any(x['field']=='unit.identity'and x['status']=='known'for x in atlas['claims']))
 def test_contextual_relation_not_direct_atlas(self):
  s=self.f.session();a=self.f.draft('a');b=self.f.draft('b')
  for x in (a,b):x['relation']['status']='contextual_selection';x['relation']['competing_target_unresolved']=True
  r=consensus(s,self.f.save(s,'a',a),self.f.save(s,'b',b));self.assertEqual(r['relation_consensus_status'],'contextual_selection');self.assertIsNone(r['selected_panel_evidence_record']['selection']);self.assertIsNone(r['selected_panel_evidence_record']['body'])
 def test_literal_disagreement_withheld(self):
  s=self.f.session();a=self.f.draft('a');b=self.f.draft('b');b['panel']['name']['literal']='Other'
  r=consensus(s,self.f.save(s,'a',a),self.f.save(s,'b',b));self.assertIn('literal_name_text',r['discrepancies']);self.assertIsNone(r['palette_query_panel_review']);self.assertEqual(r['relation_consensus_status'],'unknown');self.assertIsNone(r['selected_panel_evidence_record'])
 def test_unresolved_direct_and_hidden_literal_rejected(self):
  s=self.f.session();d=self.f.draft();d['relation']['competing_target_unresolved']=True
  with self.assertRaises(ValueError):s.review('source','a',d)
  d=self.f.draft();d['panel']['name']['visibility']='partial'
  with self.assertRaises(ValueError):s.review('source','a',d)
  d=self.f.draft();d['bodies'][0]['visibility']='hidden'
  with self.assertRaises(ValueError):s.review('source','a',d)
 def test_ambiguous_body_pair_not_forced(self):
  s=self.f.session();a=self.f.draft('a');b=self.f.draft('b');b['bodies'].append({'body_id':'b-duplicate','role':'plausible_unit_body','visibility':'visible','bbox_xyxy_px':[10,32,30,61]});r=consensus(s,self.f.save(s,'a',a),self.f.save(s,'b',b));self.assertEqual(r['relation_consensus_status'],'unknown');self.assertIn('left_unmatched_body:a-body',r['discrepancies'])
 def test_cross_review_and_tampered_roi_rejected(self):
  s=self.f.session();a=self.f.save(s,'same',self.f.draft('a'))
  with self.assertRaises(ValueError):consensus(s,a,a)
  b=self.f.save(s,'other',self.f.draft('b'));obj=json.loads(b.read_text());obj['panel']['crop_rgb_sha256']='0'*64;b.write_text(json.dumps(obj))
  with self.assertRaises(ValueError):consensus(s,a,b)
 def test_source_tampered(self):
  s=self.f.session();(self.f.base/'source.png').write_text('modified')
  with self.assertRaises(ValueError):s.review('source','a',self.f.draft())
 def test_scene_upgrade_counts_not_independent_group(self):
  self.f.add('upgrade',self.f.im.resize((200,160)), 'creator','scene','source');x=self.f.im.copy();x.putpixel((1,1),(30,42,55));self.f.add('source2',x,'creator','other');r=coverage(self.f.session());self.assertEqual(r['source_groups'],1);self.assertEqual(r['raster_rows'],3);self.assertEqual(r['distinct_declared_scenes'],2);self.assertEqual(r['same_scene_resolution_upgrades'],1)
 def test_invalid_upgrade_and_duplicate_exact_scene_reject(self):
  self.f.add('bad',self.f.im.resize((200,160)),'x','scene','source')
  with self.assertRaises(ValueError):self.f.session()
  self.f.rows.pop();self.f.add('duplicate',self.f.im,'x','other')
  with self.assertRaises(ValueError):self.f.session()
 def test_exact_timestamp_index_optional(self):
  source=self.f.rows[0];p=self.f.base/'asset.json';p.write_text('{"generated":true}');asset={'file':p.name,'sha256':sha(p.read_bytes()),'kind':'generated_fixture_sequence'}
  i=self.f.base/'index.json';i.write_text(json.dumps({'schema_version':TIME_SCHEMA,'asset_sha256':asset['sha256'],'basis':'generated_fixture_pts','rows':[{'frame_id':'frame-one','source_sha256':source['sha256'],'frame_size':source['native_size'],'pts':40,'time_base':[1,1000],'timestamp_reviewed':True,'timestamp_reviewer_id':'fixture'}]}));source['timing']={'asset':asset,'index':{'file':i.name,'sha256':sha(i.read_bytes())},'frame_id':'frame-one'};s=self.f.session();r=s.review('source','a',self.f.draft());self.assertEqual(r['source']['timing']['pts'],40);self.assertIsNone(r['owner']);self.assertEqual(coverage(s)['explicit_timestamp_rows'],1)
 def test_exclusive_write(self):
  s=self.f.session();p=self.f.save(s,'a',self.f.draft())
  with self.assertRaises(FileExistsError):write_exclusive(p,{})
if __name__=='__main__':unittest.main()
