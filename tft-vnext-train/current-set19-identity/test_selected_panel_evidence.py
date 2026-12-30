import tempfile,unittest,copy
from pathlib import Path
from PIL import Image
from selected_panel_evidence import export_selected_panel,validate_graph,sha
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'generated.png';Image.new('RGB',(320,180),(34,55,66)).save(self.p);self.h=sha(self.p.read_bytes())
 def tearDown(self):self.tmp.cleanup()
 def record(self):
  r={'source_sha256':self.h,'verified':True,'reviewers':['a','b']}
  return {'source_sha256':self.h,'native_size':[320,180],'capture_patch':None,'timestamp':None,'owner':None,
   'panel':r|{'printed_name':'Example','outer_bbox':[230,20,310,130]},
   'body':r|{'bbox':[100,60,130,100]},
   'selection':r|{'direct_visible_selection':True,'competing_target_unresolved':False,'evidence_kind':'unambiguous_visible_selection','selection_bbox':[98,88,132,108]},
   'stars':r|{'visible_pip_count':2,'bbox':[250,22,270,29]},
   'panel_items':r|{'visible_square_count':2,'bbox':[235,70,275,90]},
   'body_items':r|{'visible_square_count':2,'bbox':[99,50,121,60]},
   'icon_group_correspondence':r|{'matching_visible_square_appearances':True,'individual_pairs_verified':False}}
 def run_(self,r):
  return export_selected_panel(self.p,self.h,r,locator='generated-fixture',group_key='generated',private=False)
 def test_exact_reviewed_counts_and_edges(self):
  a,g=self.run_(self.record());self.assertEqual(len(g['reviewed_associations']),2);self.assertEqual([o['value'] for o in g['visual_observations']],['Example',2,2,2])
  self.assertEqual(sorted(c['field'] for c in a['claims'] if c['status']=='known'),['geometry.body','hud.text_raw']);self.assertIsNone(g['canonical_identity'])
 def test_no_direct_link_no_icon_group_edge(self):
  for change in ({'direct_visible_selection':False},{'competing_target_unresolved':True},{'reviewers':['a']},{'evidence_kind':'ring_shape_machine_candidate'},{'selection_bbox':[5,5,10,10]}):
   r=self.record();r['selection'].update(change);a,g=self.run_(r);self.assertEqual(g['reviewed_associations'],[])
 def test_mismatched_counts_block_only_correspondence(self):
  r=self.record();r['body_items']['visible_square_count']=1;_,g=self.run_(r);self.assertEqual([x['kind']for x in g['reviewed_associations']],['selected_detail_panel_for_body'])
 def test_missing_body_leaves_panel_only(self):
  r=self.record();r.pop('body');a,g=self.run_(r);self.assertEqual(g['reviewed_associations'],[]);self.assertEqual([o['kind']for o in g['visual_observations']],['printed_panel_name','visible_panel_star_pips','visible_item_square_count'])
 def test_reviewer_disagreement_withholds_stars(self):
  r=self.record();r['stars']['reviewers']=['a'];_,g=self.run_(r);self.assertNotIn('visible_panel_star_pips',[o['kind']for o in g['visual_observations']])
 def test_roi_and_source_hash(self):
  r=self.record();r['body']['bbox_roi_sha256']='0'*64
  with self.assertRaises(ValueError):self.run_(r)
  r=self.record();r['source_sha256']='0'*64
  with self.assertRaises(ValueError):self.run_(r)
 def test_tampered_graph_cross_subject_or_identity(self):
  a,g=self.run_(self.record());x=copy.deepcopy(g);x['reviewed_associations'][0]['to_subject_id']='cross-still'
  with self.assertRaises(ValueError):validate_graph(x,a)
  x=copy.deepcopy(g);x['canonical_identity']='example'
  with self.assertRaises(ValueError):validate_graph(x,a)
 def test_mutated_icon_count_or_extra_fact(self):
  a,g=self.run_(self.record());x=copy.deepcopy(g)
  for o in x['visual_observations']:
   if o['subject_id']==x['subjects']['body_item_group']:o['value']=3
  with self.assertRaises(ValueError):validate_graph(x,a)
  x=copy.deepcopy(g);x['match_id']='invented'
  with self.assertRaises(ValueError):validate_graph(x,a)
if __name__=='__main__':unittest.main()
