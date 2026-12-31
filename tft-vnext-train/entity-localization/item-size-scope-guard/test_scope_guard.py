import json,hashlib,unittest
from scope_guard import admission,correction_allowed
def fixture():
 return dict(source_sha256='a'*64,raster_dimensions=[100,100],viewport_xyxy=[0,0,100,100],capture_status='verified_native_untransformed_full_frame',scope='reviewed_world_with_panel',world_region_xyxy=[10,10,90,90],panel_outer_xyxy=[70,20,90,80],geometry_review_sha256='b'*64,scale_review_sha256='c'*64,scale_status='independently_reviewed_compatible_with_fixed_prior')
def run(d,**changes):
 raw=json.dumps(d).encode();kw=dict(expected_receipt_sha256=hashlib.sha256(raw).hexdigest(),verified_source_sha256='a'*64,verified_dimensions=[100,100],expected_geometry_review_sha256='b'*64,expected_scale_review_sha256='c'*64);kw.update(changes);return admission(raw,**kw)
class Guard(unittest.TestCase):
 def test_synthetic_guard_only(self):
  s,why=run(fixture());self.assertEqual(why,'metadata_admitted_not_semantic_truth');self.assertTrue(correction_allowed(s,[30,30,34,34],[29,29,35,35]))
  self.assertFalse(correction_allowed(s,[65,30,69,34],[64,29,73,39]));self.assertFalse(correction_allowed(s,[11,11,15,15],[9,9,17,17]));self.assertFalse(correction_allowed(None,[1,1,2,2],[1,1,2,2]))
 def test_refused_contract_variants(self):
  changes=[{'capture_status':'cropped_publisher'},{'viewport_xyxy':[0,0,99,99]},{'scale_status':'unknown'},{'scale_review_sha256':'d'*64},{'geometry_review_sha256':'d'*64},{'world_region_xyxy':None},{'panel_outer_xyxy':None},{'scope':'unknown'},{'scope':'reviewed_world_only'},{'source_sha256':'d'*64},{'raster_dimensions':[99,100]}]
  for edit in changes:
   with self.subTest(edit=edit):
    d=fixture();d.update(edit);self.assertIsNone(run(d)[0])
  d=fixture();d.pop('scope');self.assertIsNone(run(d)[0])
 def test_required_external_anchors(self):
  for k in ('expected_receipt_sha256','verified_source_sha256','expected_geometry_review_sha256','expected_scale_review_sha256'):
   self.assertIsNone(run(fixture(),**{k:None})[0])
  self.assertIsNone(run(fixture(),expected_receipt_sha256='0'*64)[0])
