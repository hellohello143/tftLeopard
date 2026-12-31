import unittest,hashlib,json,copy
from PIL import Image
from contact_target import target,target_from_source
from contact_evidence import REVIEW,sha,crop_sha
class TargetTests(unittest.TestCase):
 def setUp(self):
    self.im=Image.new('RGB',(200,120));self.h='a'*64
    self.sel={'source_sha256':self.h,'frame_size':[200,120],'observation_id':'unit-1','roi_xyxy_px':[20,10,120,90],'roi_selection_basis':'frozen_body_proposal'}
    self.roi=self.sel['roi_xyxy_px']
 def item(self,id,point=[70,50],u=4,state='visible_floor_contact',motion='stationary'):
    visible=state=='visible_floor_contact'
    return dict(schema=REVIEW,scope='independent_local_visual_contact_review',source_sha256=self.h,native_rgb_sha256=sha(self.im.tobytes()),frame_size=list(self.im.size),observation_id='unit-1',reviewer_id=id,roi_xyxy_px=self.roi,roi_rgb_sha256=crop_sha(self.im,self.roi),state=state,motion=motion,point_xy_px=point if visible else None,uncertainty_px=u if visible else None,bbox_xyxy_px=[25,15,110,80] if state=='bbox_bottom_proxy' else None,direct_visible_floor_contact_verified=visible,independent_from_other_review=True)
 def run_pair(self,a,b):
    h=sha(json.dumps(self.sel,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
    return target(self.im,self.h,self.sel,h,a,b)
 def test_agreed_normalization_and_elliptical_radius(self):
    x=self.run_pair(self.item('a'),self.item('b',[74,50],u=6))
    self.assertEqual(x['contact_uv'],[.525,.50625]);self.assertEqual(x['uncertainty_uv'],[.08,.1]);self.assertTrue(x['keypoint_mask'])
 def test_proxy_and_unknown_not_negative(self):
    for state in ('visible_mask_only','bbox_bottom_proxy','inferred','ambiguous','unavailable'):
      x=self.run_pair(self.item('a',state=state),self.item('b',state=state));self.assertFalse(x['visibility_mask']);self.assertIsNone(x['contact_uv'])
 def test_occluded_visibility_only(self):
    x=self.run_pair(self.item('a',state='occluded'),self.item('b',state='occluded'))
    self.assertEqual(x['contact_visibility'],0);self.assertTrue(x['visibility_mask']);self.assertFalse(x['keypoint_mask'])
 def test_disagreement_visibility_only(self):
    x=self.run_pair(self.item('a'),self.item('b',[90,50]))
    self.assertTrue(x['visibility_mask']);self.assertEqual(x['contact_visibility'],1);self.assertIsNone(x['contact_uv'])
 def test_combined_uncertainty_crop_edge(self):
    x=self.run_pair(self.item('a',[24,50],4),self.item('b',[28,50],7))
    self.assertTrue(x['visibility_mask']);self.assertFalse(x['keypoint_mask'])
 def test_dragged_conflict(self):
    x=self.run_pair(self.item('a',motion='dragged'),self.item('b'))
    self.assertFalse(x['visibility_mask']);self.assertFalse(x['keypoint_mask'])
 def test_selection_identity(self):
    with self.assertRaises(ValueError):target(self.im,self.h,self.sel,'0'*64,self.item('a'),self.item('b'))
    x=self.item('b');x['observation_id']='other'
    with self.assertRaises(ValueError):self.run_pair(self.item('a'),x)
 def test_no_target_derived_crops_or_same_reviewer(self):
    with self.assertRaises(ValueError):self.run_pair(self.item('a'),self.item('A'))
    self.sel['roi_selection_basis']='contact_derived'
    with self.assertRaises(ValueError):self.run_pair(self.item('a'),self.item('b'))

 def test_source_wrapper_checks_exact_encoded_hash(self):
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as d:
      path=Path(d)/"fixture.png";self.im.save(path)
      with self.assertRaises(ValueError):
        target_from_source(path,self.h,self.sel,"0"*64,path,self.h,path,self.h)
