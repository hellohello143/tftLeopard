import copy,json,tempfile,unittest
from pathlib import Path
from PIL import Image,ImageDraw
from annotation_review import Session,SCHEMA,write_exclusive,sha
from annotation_panel_display import template,validate_display,compare_display,compile_candidate_manifest,compile_review_batches,PacketSession
from panel1280_source_contract import run_source
from test_panel1280_visible_evidence_candidate import Engine
class Fixture:
 def __init__(self,base):
  self.base=Path(base);self.im=Image.new('RGB',(1280,720),(24,34,45));d=ImageDraw.Draw(self.im);d.rectangle((1114,119,1278,550),fill=(65,40,90));d.rectangle((1130,357,1174,402),fill='orange');d.rectangle((1178,357,1222,402),fill='blue');d.rectangle((1226,357,1270,402),outline='gray');d.rectangle((1196,125,1207,134),fill='yellow');d.rectangle((400,300,430,350),fill='green');self.source=self.base/'source.png';self.im.save(self.source);self.source_hash=sha(self.source.read_bytes());self.row={'source_id':'source','file':self.source.name,'sha256':self.source_hash,'native_size':[1280,720],'group_key':'creator','scene_key':'scene','same_scene_upgrade_of':None,'timing':None};self.manifest=self.base/'manifest.json';self.manifest.write_text(json.dumps({'schema_version':SCHEMA,'sources':[self.row]}));self.s=Session(self.base,self.manifest)
 def review(self,k,offset=0):
  p=self.base/(k+'_base.json');d={'panel':{'visibility':'visible','bbox_xyxy_px':[1114,119,1280,550],'name':{'visibility':'visible','bbox_xyxy_px':[1125,232,1180,250],'literal':'Example'}},'bodies':[{'body_id':k+'-body','role':'plausible_unit_body','visibility':'visible','bbox_xyxy_px':[400+offset,300,431+offset,351]}],'relation':{'status':'unknown','body_id':None,'evidence_bbox_xyxy_px':None,'competing_target_unresolved':True,'note':''}};write_exclusive(p,self.s.review('source',k,d));return p
 def draft(self,offset=0,statuses=('visible_occupied_icon','visible_occupied_icon','visible_empty_slot')):
  return {'header':{'visibility':'visible','bbox_xyxy_px':[1160,119,1234,146],'visible_pip_count':1},'slot_layout':{'expected_visible_slot_indices':[0,1,2],'complete_expected_layout_reviewed':True},'slots':[{'slot':i,'visibility':v,'bbox_xyxy_px':None if v=='unknown'else [1130+48*i+offset,357,1174+48*i+offset,402]}for i,v in enumerate(statuses)]}
 def save(self,k,review,draft):
  p=self.base/(k+'_display.json');write_exclusive(p,validate_display(self.s,review,draft));return p
 def both(self,a=None,b=None):
  x=self.review('one');y=self.review('two',1);l=self.save('one',x,a or self.draft());r=self.save('two',y,b or self.draft(1));return x,l,y,r
 def compare(self,a=None,b=None):return compare_display(self.s,*self.both(a,b),'en_US')
class Tests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.f=Fixture(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_agreed_slots_header_strict_and_atlas_compatible(self):
  p=self.f.compare();self.assertEqual(p['display_discrepancies'],[]);e=p['equipment_display'];self.assertTrue(e['complete_display_group']);self.assertEqual(e['reviewed_visible_icon_count'],2);self.assertEqual(p['header']['visible_pip_count'],1);self.assertEqual(p['panel1280_review']['header_visibility'],'complete_visible');self.assertIsNone(p['unit_star_tier'])
  r=run_source(self.f.source,self.f.source_hash,p['panel1280_review'],'en_US',Engine());self.assertTrue(r['equipment_display']['complete_visible_group']);self.assertEqual(r['equipment_display']['reviewed_visible_icon_count'],2);self.assertIsNone(r['equipment_display']['inventory_state']);self.assertIsNone(r['item_group_rank']['spatial_candidate_id']);self.assertIsNone(r['canonical_identity'])
  from selected_panel_evidence import export_selected_panel
  atlas,graph=export_selected_panel(self.f.source,self.f.source_hash,p['selected_panel_evidence_record'],locator='generated-panel-source',group_key='creator',private=True);self.assertIn('visible_panel_star_pips',[x['kind']for x in graph['visual_observations']]);self.assertIn('visible_item_square_count',[x['kind']for x in graph['visual_observations']]);self.assertIsNone(graph['canonical_identity'])
 def test_partial_slot_unknown_total_but_visible_lower_bound(self):
  a=self.f.draft(statuses=('partial_or_occluded','visible_occupied_icon','visible_empty_slot'));b=self.f.draft(1,statuses=('partial_or_occluded','visible_occupied_icon','visible_empty_slot'));p=self.f.compare(a,b);e=p['equipment_display'];self.assertFalse(e['complete_display_group']);self.assertIsNone(e['reviewed_visible_icon_count']);self.assertEqual(e['reviewed_visible_occupied_lower_bound'],1);self.assertEqual(e['slots'][0]['visibility'],'partial_or_occluded');r=run_source(self.f.source,self.f.source_hash,p['panel1280_review'],'en_US',Engine());self.assertFalse(r['equipment_display']['complete_visible_group']);self.assertIsNone(r['equipment_display']['reviewed_visible_icon_count'])
 def test_conflicting_slot_and_pip_withhold(self):
  a=self.f.draft();b=self.f.draft(1,statuses=('visible_empty_slot','visible_occupied_icon','visible_empty_slot'));b['header']['visible_pip_count']=2;p=self.f.compare(a,b);self.assertIn('slot_0_visibility',p['display_discrepancies']);self.assertIn('header_pip_count',p['display_discrepancies']);self.assertEqual(p['equipment_display']['slots'][0]['visibility'],'unknown');self.assertIsNone(p['equipment_display']['reviewed_visible_icon_count']);self.assertIsNone(p['header']['visible_pip_count'])
 def test_reviewed_zero_display_not_inventory(self):
  a=self.f.draft(statuses=('visible_empty_slot',)*3);b=self.f.draft(1,statuses=('visible_empty_slot',)*3);p=self.f.compare(a,b);self.assertEqual(p['equipment_display']['reviewed_visible_icon_count'],0);self.assertIsNone(p['inventory_state']);r=run_source(self.f.source,self.f.source_hash,p['panel1280_review'],'en_US',Engine());self.assertTrue(r['equipment_display']['complete_visible_group']);self.assertEqual(r['equipment_display']['reviewed_visible_icon_count'],0);self.assertIsNone(r['equipment_display']['item_identities'])
 def test_missing_expected_and_unattested_inventory(self):
  a=self.f.draft();b=self.f.draft(1);b['slots'].pop();b['slot_layout']['complete_expected_layout_reviewed']=False;p=self.f.compare(a,b);self.assertFalse(p['equipment_display']['expected_layout_consensus']);self.assertFalse(p['equipment_display']['complete_display_group']);self.assertIsNone(p['equipment_display']['reviewed_visible_icon_count']);self.assertEqual(p['equipment_display']['slots'][2]['visibility'],'unknown')
 def test_header_literal_known_but_fixed_crop_not_complete(self):
  a=self.f.draft();b=self.f.draft(1)
  for x in (a,b):x['header']['bbox_xyxy_px']=[1190,123,1211,136]
  p=self.f.compare(a,b);self.assertEqual(p['header']['visible_pip_count'],1);self.assertEqual(p['panel1280_review']['header_visibility'],'unknown')
 def test_reject_geometry_overlap_outside_and_hidden_counts(self):
  r=self.f.review('a');d=self.f.draft();d['slots'][1]['bbox_xyxy_px']=d['slots'][0]['bbox_xyxy_px']
  with self.assertRaises(ValueError):validate_display(self.f.s,r,d)
  d=self.f.draft();d['slots'][0]['bbox_xyxy_px']=[0,0,20,20]
  with self.assertRaises(ValueError):validate_display(self.f.s,r,d)
  d=self.f.draft();d['header']['visibility']='partial'
  with self.assertRaises(ValueError):validate_display(self.f.s,r,d)
  d=self.f.draft();d['slots'][0]['visibility']='unknown'
  with self.assertRaises(ValueError):validate_display(self.f.s,r,d)
 def test_tamper_and_same_reviewer_reject(self):
  x,l,y,r=self.f.both();q=json.loads(r.read_text());q['slots'][0]['crop_rgb_sha256']='0'*64;r.write_text(json.dumps(q))
  with self.assertRaises(ValueError):compare_display(self.f.s,x,l,y,r,'en_US')
  with self.assertRaises(ValueError):compare_display(self.f.s,x,l,x,l,'en_US')
 def test_packet_compile_exact_and_mutation_rejected(self):
  p=self.f.compare();q=self.f.base/'packet.json';write_exclusive(q,p);c=compile_candidate_manifest(self.f.s,[q]);self.assertEqual(c['rows'][0]['reviewed_visible_icon_count'],2);self.assertEqual(c['source_groups'],1);self.assertEqual(c['declared_distinct_scenes'],1);self.assertEqual(c['rows'][0]['scene_key'],'scene');self.assertEqual(c['rows'][0]['group'],'creator')
  with self.assertRaises(ValueError):compile_candidate_manifest(self.f.s,[q,q])
  p['panel1280_candidate_row']['reviewed_visible_icon_count']=3;q.write_text(json.dumps(p))
  with self.assertRaises(ValueError):compile_candidate_manifest(self.f.s,[q])
 def test_explicit_zero_pips_not_unit_tier(self):
  a=self.f.draft();b=self.f.draft(1);a['header']['visible_pip_count']=b['header']['visible_pip_count']=0;p=self.f.compare(a,b);self.assertEqual(p['header']['visible_pip_count'],0);self.assertIsNone(p['unit_star_tier'])
 def test_immutable_multi_batch_compile(self):
  root=self.f.base;batch=[]
  for i in (1,2):
   sub=root/f'batch{i}';sub.mkdir();f=Fixture(sub);f.im.putpixel((1,1),(i,2,3));f.im.save(f.source);f.source_hash=sha(f.source.read_bytes());f.row.update(file=str(f.source.relative_to(root)),sha256=f.source_hash,group_key=f'creator{i}',scene_key=f'scene{i}');f.manifest.write_text(json.dumps({'schema_version':SCHEMA,'sources':[f.row]}));f.s=Session(root,f.manifest);p=f.compare();q=sub/'packet.json';write_exclusive(q,p);batch.append({'manifest':str(f.manifest.relative_to(root)),'packet':str(q.relative_to(root))})
  c=compile_review_batches(root,batch);self.assertEqual(len(c['rows']),2);self.assertEqual(len(c['source_manifest_sha256s']),2);self.assertEqual(c['source_groups'],2);self.assertEqual(c['declared_distinct_scenes'],2)
 def test_same_scene_upgrade_separate_diagnostic(self):
  f=self.f;low=f.base/'low.png';f.im.resize((640,360)).save(low);f.row['same_scene_upgrade_of']='low';old={'source_id':'low','file':low.name,'sha256':sha(low.read_bytes()),'native_size':[640,360],'group_key':'creator','scene_key':'scene','same_scene_upgrade_of':None,'timing':None};f.manifest.write_text(json.dumps({'schema_version':SCHEMA,'sources':[old,f.row]}));f.s=Session(f.base,f.manifest);p=f.compare();q=f.base/'packet.json';write_exclusive(q,p)
  with self.assertRaises(ValueError):compile_candidate_manifest(f.s,[q])
  self.assertEqual(len(compile_candidate_manifest(f.s,[q],allow_same_scene_resolution_diagnostics=True)['rows']),1)
 def test_packet_session_cache_exact_and_tamper_fail_closed(self):
  f=self.f;s=PacketSession(f.base,f.manifest);one=s.frame('source');two=s.frame('source');self.assertEqual(one[2],two[2]);self.assertEqual(one[1],two[1]);self.assertEqual(sha(one[0].tobytes()),sha(two[0].tobytes()));two[0].putpixel((1,1),(0,0,0));self.assertEqual(sha(s.frame('source')[0].tobytes()),sha(one[0].tobytes()));f.source.write_text('mutated')
  with self.assertRaises(ValueError):s.frame('source')
 def test_template_has_no_assumed_inventory(self):
  a=template([0,1,2]);self.assertFalse(a['slot_layout']['complete_expected_layout_reviewed']);self.assertTrue(all(x['visibility']=='unknown'for x in a['slots']));self.assertIsNone(a['header']['visible_pip_count'])
if __name__=='__main__':unittest.main()
