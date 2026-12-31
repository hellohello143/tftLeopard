import copy,tempfile,unittest
from pathlib import Path
from PIL import Image
import numpy as np
from contract import validate,coco,digest,VERSION
class Tests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def source(self,n,part='train'):
    p=self.root/f'generated-{n}.png'
    a=np.random.default_rng(n).integers(0,256,(80,128,3),dtype=np.uint8);Image.fromarray(a).save(p)
    return dict(id=f'generated-{n}',file=p.name,sha256=digest(p),frame_size=[128,80],partition=part,creator_group=f'creator-{n}',video_group=f'video-{n}',match_group=f'match-{n}',duplicate_group=f'family-{n}',rights=dict(basis='generated_original',permission_reference='original procedural fixture',training_allowed=True,redistribute_allowed=False),scene='gameplay',coverage='exhaustive_visible',review_region=[0,0,128,80],reviewers=['generated-fixture-a','generated-fixture-b'],review_status='adjudicated',verified_empty_actor_region=False,bodies=[dict(bbox_xyxy_px=[12,10,42,52],kind='visible_actor',visibility='clear',zone_hint='field',identity=None,owner=None,cell=None)],ignore_regions=[])
 def doc(self,*rows):return dict(version=VERSION,sources=list(rows))
 def test_valid_and_coco(self):
    d=self.doc(self.source(1),self.source(2,'calibration'),self.source(3,'locked_test'));q=validate(d,self.root);self.assertEqual(q['train']['body'],1);self.assertEqual(coco(d,self.root,'train')['annotations'][0]['bbox'],[12,10,30,42])
 def test_rights_block(self):
    a=self.source(1);a['rights']['training_allowed']=False;self.assertRaises(ValueError,validate,self.doc(a),self.root)
 def test_real_authorization_attestation_required(self):
    a=self.source(1);a['rights']['basis']='owner_authorized_recording';self.assertRaises(ValueError,validate,self.doc(a),self.root);a['rights'].update(authorization_review_status='explicitly_reviewed',authorization_reviewed_by='fixture-reviewer',authorization_scope_note='private body detector training fixture only');validate(self.doc(a),self.root)
 def test_creator_leak(self):
    a=self.source(1);b=self.source(2,'locked_test');b['creator_group']=a['creator_group'];self.assertRaises(ValueError,validate,self.doc(a,b),self.root)
 def test_within_creator_explicit_scope(self):
    a=self.source(1);b=self.source(2,'locked_test');b['creator_group']=a['creator_group'];d=self.doc(a,b);d['split_policy']='within_creator_match_disjoint';validate(d,self.root);self.assertEqual(coco(d,self.root,'train')['info']['split_policy'],'within_creator_match_disjoint');b['match_group']=a['match_group'];self.assertRaises(ValueError,validate,d,self.root)
 def test_partial_to_train_block(self):
    a=self.source(1);a['coverage']='partial_diagnostic';self.assertRaises(ValueError,validate,self.doc(a),self.root)
 def test_missing_second_review(self):
    a=self.source(1,'locked_test');a['reviewers']=['fixture'];self.assertRaises(ValueError,validate,self.doc(a),self.root)
 def test_exact_source_hash(self):
    a=self.source(1);a['sha256']='0'*64;self.assertRaises(ValueError,validate,self.doc(a),self.root)
 def test_ignore_aware_required(self):
    a=self.source(1);a['review_region']=[5,5,100,76];a['ignore_regions']=[dict(bbox_xyxy_px=[50,30,92,60],reason='occluded')];d=self.doc(a)
    self.assertRaises(ValueError,coco,d,self.root,'train');q=coco(d,self.root,'train',ignore_aware=True);self.assertEqual(sum(v['iscrowd'] for v in q['annotations']),5)
 def test_no_missing_positive_negative(self):
    a=self.source(1);a['bodies']=[];self.assertRaises(ValueError,validate,self.doc(a),self.root);a['verified_empty_actor_region']=True;self.assertEqual(validate(self.doc(a),self.root)['train']['negative_frames'],1)
 def test_postgame_body_disallowed(self):
    a=self.source(1);a['scene']='postgame';self.assertRaises(ValueError,validate,self.doc(a),self.root)
 def test_neutral_claim_not_context(self):
    a=self.source(1);a['bodies'][0]['kind']='visible_neutral_actor';self.assertRaises(ValueError,validate,self.doc(a),self.root)
 def test_identity_prohibited(self):
    a=self.source(1);a['bodies'][0]['owner']='guess';self.assertRaises(ValueError,validate,self.doc(a),self.root)
 def test_intake_does_not_authorize(self):
    from intake import draft
    a=self.source(15);q=draft(self.root,[a['file']],creator='owner',recording='recording-1',match='match-1',duplicate_family='copy-family-1',partition='train');z=q['sources'][0];self.assertEqual(z['sha256'],a['sha256']);self.assertFalse(z['rights']['training_allowed']);self.assertFalse(z['verified_empty_actor_region']);self.assertRaises(ValueError,validate,q,self.root)
 def test_near_duplicate_screening(self):
    a=self.source(1);b=self.source(2,'locked_test');im=Image.open(self.root/a['file']);im.resize((256,160),Image.Resampling.NEAREST).save(self.root/b['file']);b['sha256']=digest(self.root/b['file']);b['frame_size']=[256,160]
    self.assertRaisesRegex(ValueError,'near-duplicate',validate,self.doc(a,b),self.root)
if __name__=='__main__':unittest.main()
