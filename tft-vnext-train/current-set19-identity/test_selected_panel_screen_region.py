import unittest,tempfile
from pathlib import Path
from PIL import Image
from selected_panel_evidence import export_selected_panel,sha
from selected_panel_screen_region import export_screen_region
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'generated.png';Image.new('RGB',(320,180),(30,50,40)).save(self.p);self.h=sha(self.p.read_bytes())
  self.r={'source_sha256':self.h,'verified':True,'reviewers':['a','b']}
  s={'source_sha256':self.h,'native_size':[320,180],'panel':self.r|{'printed_name':'Example','outer_bbox':[240,10,310,150]},'body':self.r|{'bbox':[100,100,130,140]},'selection':self.r|{'direct_visible_selection':True,'competing_target_unresolved':False,'evidence_kind':'unambiguous_visible_selection','selection_bbox':[99,130,131,145]}}
  self.a,self.g=export_selected_panel(self.p,self.h,s,locator='generated',group_key='generated',private=False)
 def tearDown(self):self.tmp.cleanup()
 def record(self):return {'source_sha256':self.h,'native_size':[320,180],'view':self.r|{'reviewed_visible_context':True,'role':'observer','bbox':[0,0,30,20]},'region':self.r|{'display_region_kind':'near_bench_display_strip','bbox':[40,125,230,160]},'contact':self.r|{'contact_observed':True,'point_xy_px':[114,139],'uncertainty_px':3}}
 def run_(self,r):return export_screen_region(self.p,self.a,self.g,r)
 def test_display_only(self):
  o=self.run_(self.record());self.assertEqual(o['display_region_association_status'],'reviewed_source_display_region_only');self.assertEqual(o['view_role'],'observer');self.assertEqual(o['display_region_kind'],'near_bench_display_strip')
  self.assertTrue(all(o[k] is None for k in ('ownership','capture_patch','timestamp','canonical_identity','deployment_cell','bench_slot')))
 def test_uncertain_contact_and_boundary(self):
  for over in ({'contact_observed':False},{'uncertainty_px':20},{'point_xy_px':[10,139]},{'reviewers':['a']}):
   r=self.record();r['contact'].update(over);self.assertEqual(self.run_(r)['display_region_association_status'],'unknown')
 def test_unknown_view(self):
  r=self.record();r['view']['reviewed_visible_context']=False;self.assertEqual(self.run_(r)['view_role'],'unknown')
 def test_owner_or_source_mutation(self):
  r=self.record();r['owner']='invented'
  with self.assertRaises(ValueError):self.run_(r)
  r=self.record();r['source_sha256']='0'*64
  with self.assertRaises(ValueError):self.run_(r)
if __name__=='__main__':unittest.main()
