import tempfile,unittest,copy
from pathlib import Path
from PIL import Image
from reviewed_tooltip_evidence import export_tooltip_review,validate_tooltip_graph,sha
class TestTooltip(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'generated.png';Image.new('RGB',(320,180),(44,55,66)).save(self.p);self.h=sha(self.p.read_bytes())
 def tearDown(self):self.tmp.cleanup()
 def record(self):
  c={'source_sha256':self.h,'verified':True,'reviewers':['a','b']}
  return {'source_sha256':self.h,'native_size':[320,180],'capture_patch':None,'timestamp':None,'owner':None,'clicked_outcome':None,'world_body_holder':None,'canonical_item_id':None,
  'tooltip':c|{'printed_title':'Example item','outer_bbox':[10,10,130,90],'title_bbox':[20,16,100,28],'icon_bbox':[12,14,26,28]},
  'stats':[c|{'printed_stat_text':'+15','bbox':[20,30,60,40]}],
  'description_summary':c|{'reviewed_visible_summary':'reviewer summary not raw title','bbox':[15,40,100,60]},
  'footer':c|{'role':'printed_equipped_item_owner_footer','printed_text':'Example unit','text_bbox':[30,75,80,86]},
  'armory':c|{'outer_bbox':[140,90,310,175],'offers':[c|{'printed_title':'Offered A','outer_bbox':[150,100,220,170],'title_bbox':[155,140,210,155]},c|{'printed_title':'Offered B','outer_bbox':[230,100,300,170],'title_bbox':[235,140,292,155]}]}}
 def run_(self,r):
  return export_tooltip_review(self.p,self.h,r,locator='generated',group_key='generated',private=False)
 def test_literal_title_footer_offers_only(self):
  a,g=self.run_(self.record());self.assertEqual(len(g['display_associations']),1)
  raw=[c['value']for c in a['claims'] if c['status']=='known'];self.assertEqual(raw,['Example item','+15','Example unit','Offered A','Offered B'])
  self.assertTrue(all(c['field']=='hud.text_raw' for c in a['claims'] if c['status']=='known'))
  self.assertIsNone(g['clicked_outcome']);self.assertIsNone(g['world_body_holder']);self.assertIsNone(g['canonical_item_id'])
 def test_consumable_target_role_separate(self):
  r=self.record();r['footer']['role']='printed_consumable_target_footer';_,g=self.run_(r)
  self.assertEqual(g['display_associations'][0]['role'],'printed_consumable_target_footer');self.assertIsNone(g['owner'])
 def test_unknown_or_absent_footer(self):
  r=self.record();r.pop('footer');_,g=self.run_(r);self.assertEqual(g['display_associations'],[]);self.assertIn('footer_literal_or_semantics',g['unknowns'])
  r=self.record();r['footer'].update(role='reviewed_no_visible_footer',printed_text=None,reviewed_region_bbox=[10,10,130,90]);a,g=self.run_(r)
  self.assertEqual(g['display_associations'],[]);self.assertTrue(any(o['kind']=='no_visible_tooltip_footer' for o in g['visual_observations']));self.assertNotIn('Example unit',[c['value']for c in a['claims']])
 def test_machine_or_disagreement_no_literal(self):
  r=self.record();r['tooltip']['reviewers']=['a'];a,g=self.run_(r);self.assertNotIn('Example item',[c['value']for c in a['claims']]);self.assertEqual(g['display_associations'],[])
 def test_no_clicked_or_holder_fact(self):
  for k in ('clicked_outcome','world_body_holder','canonical_item_id','owner','timestamp'):
   r=self.record();r[k]='invented'
   with self.assertRaises(ValueError):self.run_(r)
 def test_roi_tamper_and_cross_still(self):
  r=self.record();r['tooltip']['title_bbox_roi_sha256']='0'*64
  with self.assertRaises(ValueError):self.run_(r)
  a,g=self.run_(self.record());x=copy.deepcopy(g);x['display_associations'][0]['to_subject_id']='cross-still'
  with self.assertRaises(ValueError):validate_tooltip_graph(x,a)
 def test_role_mutation_and_extra_fact_rejected(self):
  a,g=self.run_(self.record());x=copy.deepcopy(g);x['display_associations'][0]['role']='printed_consumable_target_footer'
  with self.assertRaises(ValueError):validate_tooltip_graph(x,a)
  x=copy.deepcopy(g);x['game_id']='invented'
  with self.assertRaises(ValueError):validate_tooltip_graph(x,a)
 def test_visible_consumable_count_not_application(self):
  r=self.record();r['footer']['role']='printed_consumable_target_footer';r['remaining_uses']={'source_sha256':self.h,'verified':True,'reviewers':['a','b'],'consumable_context_reviewed':True,'visible_uses_count':6,'bbox':[85,16,125,28]}
  a,g=self.run_(r);o=next(x for x in g['visual_observations'] if x['kind']=='visible_consumable_remaining_uses_count');self.assertEqual(o['value'],6);self.assertFalse(o['literal_text']);self.assertIsNone(g['clicked_outcome'])
  r['remaining_uses']['consumable_context_reviewed']=False;_,g=self.run_(r);self.assertNotIn('visible_consumable_remaining_uses_count',[x['kind'] for x in g['visual_observations']])
if __name__=='__main__':unittest.main()
