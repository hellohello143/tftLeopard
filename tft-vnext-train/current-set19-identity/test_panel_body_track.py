import unittest, hashlib
from panel_body_track import *
def hash_(s):return hashlib.sha256(str(s).encode()).hexdigest()
def f(i,**kwargs):
 return dict(source_sha256=hash_(i),frame_size=[1280,720],asset_sha256=hash_('fixture'),pts=i,time_base=[1,10],temporal_provenance_verified=True,timestamp_evidence_id='pts'+str(i),context_verified=True,context_evidence_id='ctx',view='own',phase='planning',viewed_owner_id='p',camera_id='camera',segment_id='segment',stage='3-1',patch='19.2',patch_verified=True,patch_evidence_id='patch',continuity_clear_verified=True,continuity_review_id='interval'+str(i),camera_cut=False,roster_change=False)|kwargs
def b(frame,k='x',**kwargs):
 return dict(body_id=k,source_sha256=frame['source_sha256'],body_review_verified=True,body_review_id='review'+k,visible=True,owner_id='p',geometry_verified=True,cell=[0,1],board_xy=[1.,0.],point_error_hex=.02,bbox=[2,2,32,40],appearance=[1.,0.],appearance_model_id='feature-v1',appearance_evidence_id='feature'+k)|kwargs
def a(frame,k='x',**kwargs):
 return dict(source_sha256=frame['source_sha256'],body_id=k,association_kind='unambiguous_visible_selection',association_verified=True,printed_name_verified=True,printed_name='Sona',name_evidence_id='name',association_evidence_id='association')|kwargs
def tr():
 return PanelBodyTracker(lambda name:{'sona'} if name=='Sona' else {'akali1','akali2'} if name=='Akali' else set())
def start(t):
 q=f(0);return t.step(q,[b(q)],[a(q)])[0]
class Tests(unittest.TestCase):
 def test_anchor_and_renamed_frame_local_ids(self):
  t=tr();self.assertEqual(start(t)['canonical_id'],'sona')
  q=f(1);r=t.step(q,[b(q,'new')])[0];self.assertEqual(r['status'],'unconfirmed_track_hypothesis');self.assertEqual(r['candidate_identity'],'sona');self.assertIsNone(r['canonical_id'])
 def test_static_same_frame_direct_label_never_crosses(self):
  t=tr();p=f(0,pts=None);q=f(1,pts=None)
  self.assertEqual(t.step(p,[b(p)],[a(p)])[0]['canonical_id'],'sona');self.assertIsNone(t.step(q,[b(q)])[0]['candidate_identity'])
 def test_reset_conditions(self):
  for override in ({'view':'scouted'},{'phase':'combat'},{'camera_cut':True},{'roster_change':True},{'stage':'3-2'},{'camera_id':'new'},{'viewed_owner_id':'other'},{'segment_id':'new'},{'asset_sha256':hash_('new')},{'patch_verified':False},{'patch':'19.1'},{'context_verified':False},{'continuity_clear_verified':False},{'continuity_review_id':None},{'timestamp_evidence_id':None},{'temporal_provenance_verified':False},{'pts':0},{'pts':10},{'source_sha256':hash_(0)}):
   t=tr();start(t);q=f(1,**override);self.assertIsNone(t.step(q,[b(q)])[0]['candidate_identity'],override)
 def test_body_fail_closed(self):
  for override in ({'visible':False},{'geometry_verified':False},{'body_review_verified':False},{'body_review_id':None},{'owner_id':'other'},{'source_sha256':hash_(888)},{'cell':None},{'point_error_hex':.3},{'bbox':[0,0,10000,10000]}):
   t=tr();q=f(0);r=t.step(q,[b(q,**override)],[a(q)])[0];self.assertIsNone(r['canonical_id'],override)
 def test_anchor_reject(self):
  for override in ({'association_kind':'context_only'},{'association_verified':False},{'printed_name_verified':False},{'name_evidence_id':''},{'association_evidence_id':''},{'printed_name':'Akali'},{'printed_name':'Other'},{'source_sha256':hash_(80)}):
   t=tr();q=f(0);r=t.step(q,[b(q)],[a(q,**override)])[0];self.assertIsNone(r['canonical_id'],override)
 def test_duplicate_occupancy(self):
  t=tr();start(t);q=f(1);r=t.step(q,[b(q,'x'),b(q,'y')]);self.assertTrue(all(x['candidate_identity'] is None for x in r))
 def test_conflicting_direct_anchors(self):
  t=tr();start(t);q=f(1);r=t.step(q,[b(q)],[a(q),a(q,printed_name='Akali')]);self.assertIsNone(r[0]['candidate_identity'])
 def test_no_movement_or_dissimilar_reassignment(self):
  for override in ({'cell':[0,2]},{'board_xy':[1.4,0.]},{'appearance':[0.,1.]},{'appearance':None},{'appearance_evidence_id':None},{'appearance_model_id':'other'}):
   t=tr();start(t);q=f(1);r=t.step(q,[b(q,**override)])[0];self.assertIsNone(r['candidate_identity'],override)
 def test_expires_on_missing_observation(self):
  t=tr();start(t);t.step(f(1),[]);q=f(2);self.assertIsNone(t.step(q,[b(q)])[0]['candidate_identity'])
 def test_anchor_age(self):
  t=tr();start(t)
  for i in range(1,12):
   q=f(i);r=t.step(q,[b(q)])[0];self.assertEqual(r['candidate_identity'],'sona' if i<=10 else None)
 def test_geometry_adapter_rejects_detector_proposal(self):
  q=f(0);geo=dict(source_sha256=q['source_sha256'],frame_size=q['frame_size'],view='own',phase='planning',calibration_status='accepted',owner_alignment='near_same_as_screen',positions=[dict(observation_id='x',status='candidate_only',anchor_kind='bbox_bottom_center',point_status='inferred_source_pixel',deployment_rc=None,bbox_xyxy_px=[2,2,32,40])])
  body=from_geometry(q,geo,{'x':b(q)})[0]
  self.assertIsNone(tr().step(q,[body],[a(q)])[0]['canonical_id'])
 def test_geometry_adapter_accepts_reviewed_source(self):
  q=f(0);geo=dict(source_sha256=q['source_sha256'],frame_size=q['frame_size'],view='own',phase='planning',calibration_status='accepted',owner_alignment='near_same_as_screen',positions=[dict(observation_id='x',status='reviewed_point_mapped_under_calibration',anchor_kind='reviewed_contact',point_status='reviewed_source_pixel',deployment_rc=[0,1],cell={'region':'board'},board_plane_xy=[1.,0.],board_plane_error_bound=.02,bbox_xyxy_px=[2,2,32,40])])
  body=from_geometry(q,geo,{'x':b(q)})[0]
  self.assertEqual(tr().step(q,[body],[a(q)])[0]['canonical_id'],'sona')
  with self.assertRaises(ValueError):from_geometry(f(1),geo,{})
 def test_track_never_canonical(self):
  t=tr();start(t)
  for i in range(1,5):
   q=f(i);self.assertIsNone(t.step(q,[b(q)])[0]['canonical_id'])
if __name__=='__main__':unittest.main()
