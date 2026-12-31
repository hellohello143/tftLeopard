import copy,unittest,hashlib
from PIL import Image,ImageDraw
from layout_gate import *
import diagnostic_gate as diag
def h(t):return sha(str(t).encode())
def sig(p):
    return dict(set_id='synthetic_set_A' if p=='A' else 'synthetic_set_B',marketing_patch='fixture_patch_'+p,client_build='fixture_build_'+p,platform='fixture_desktop',channel='fixture',queue='fixture_queue',locale_layout_profile='fixture_en',hud_scale_profile='fixture_scale',layout_revision='fixture_revision_'+p,native_viewport=[640,360])
def anchors(p):
    shift=0 if p=='A' else 120
    return [dict(anchor_id='top_rail',feature_family='progress_track',envelope=[30+shift,5,160+shift,35],width_range=[95,110],height_range=[4,10]),dict(anchor_id='side_frame',feature_family='sidebar_frame',envelope=[20+shift,100,70+shift,225],width_range=[10,20],height_range=[80,100])]
def fixture(p='A'):
    model={k:h(k) for k in MODELS}
    r=dict(schema=SCHEMA,scope='generated_fixture_only',model_binding=model,independent_compatibility_registry_reviewed=True,registry_review_sha256=h('registry'),entries=[dict(source_kind='generated_fixture',signature=sig(k),profile_id=k,compatibility_review_sha256=h(k),compatibility_independently_reviewed=True,anchors=anchors(k)) for k in ('A','B')])
    im=Image.new('RGB',(640,360),(18,21,34));d=ImageDraw.Draw(im);off=0 if p=='A' else 120
    b=[[40+off,10,140+off,17],[30+off,110,45+off,200]]
    for box in b:d.rectangle(box,fill=(52,175,190))
    meta=dict(schema=SCHEMA,scope=r['scope'],source_kind='generated_fixture',model_binding=model,source_use_authorized=True,build_independently_verified=True,layout_independently_verified=True,reviewer_id='fixture_metadata_reviewer',build_evidence_sha256=h('build'),layout_evidence_sha256=h('layout'),authorization_evidence_sha256=h('rights'),asset_sha256=h('asset'),frame_sha256=h('frame'),pts=14,time_base=[1,30],signature=sig(p),decoded_rgb_sha256=rgb_hash(im))
    visual=dict(schema=SCHEMA,scope=r['scope'],model_binding=model,reviewer_id='fixture_visual_reviewer',structural_geometry_independently_reviewed=True,target_numeric_ocr_used=False,anchor_evidence_sha256=h('oracle_geometry_fixture'),asset_sha256=meta['asset_sha256'],frame_sha256=meta['frame_sha256'],pts=meta['pts'],time_base=meta['time_base'],native_viewport=[640,360],decoded_rgb_sha256=rgb_hash(im),observations=[dict(anchor_id=a,status='visible',bbox=q) for a,q in zip(('top_rail','side_frame'),b)])
    return im,meta,visual,r,model
class Tests(unittest.TestCase):
 def setUp(self):self.im,self.m,self.v,self.r,self.model=fixture()
 def gate(self,m=None,v=None,r=None,model=None):
    m=self.m if m is None else m;v=self.v if v is None else v;r=self.r if r is None else r;model=self.model if model is None else model
    return both_compatible(self.im,m,digest(m),v,digest(v),r,digest(r),model)
 def test_positive(self):
    self.assertTrue(self.gate()['eligible']);call=[]
    val=predict(self.im,self.m,digest(self.m),self.v,digest(self.v),self.r,digest(self.r),self.model,lambda x:call.append(1) or {'sentinel':1})
    self.assertEqual(call,[1]);self.assertEqual(val['frozen_prediction'],{'sentinel':1});self.assertIsNone(val['game_state'])
 def test_unknown_and_legacy_no_predict(self):
    for v in ({},dict(self.m,signature=dict(sig('A'),set_id='historical_fixture_set')),dict(self.m,build_independently_verified=False)):
        x=predict(self.im,v,digest(v),self.v,digest(self.v),self.r,digest(self.r),self.model,lambda im:self.fail('unexpected model call'))
        self.assertFalse(x['predictor_invoked']);self.assertTrue(all(a['value'] is None for a in x['fields'].values()))
 def test_conflicting_metadata_visual(self):
    x=self.gate(m=dict(self.m,signature=sig('B')));self.assertFalse(x['eligible']);self.assertEqual(x['reason'],'metadata_visual_profile_contradiction')
 def test_missing_visual_anchor(self):
    v=copy.deepcopy(self.v);v['observations'][0].update(status='occluded',bbox=None);x=self.gate(v=v);self.assertFalse(x['eligible']);self.assertEqual(x['status'],'unverified_layout')
 def test_visual_conflict(self):
    v=copy.deepcopy(self.v);v['observations'][0]['bbox']=[250,10,350,17];x=self.gate(v=v);self.assertFalse(x['eligible']);self.assertEqual(x['status'],'unsupported_layout')
 def test_numeric_ocr_not_visual_evidence(self):
    self.assertFalse(self.gate(v=dict(self.v,target_numeric_ocr_used=True))['eligible'])
 def test_duplicate_anchor_rejected(self):
    v=copy.deepcopy(self.v);v['observations'].append(copy.deepcopy(v['observations'][0]));self.assertFalse(self.gate(v=v)['eligible'])
 def test_same_reviewer_invalid(self):
    self.assertFalse(self.gate(v=dict(self.v,reviewer_id=self.m['reviewer_id']))['eligible'])
 def test_frame_binding(self):
    self.assertFalse(self.gate(v=dict(self.v,pts=15))['eligible']);self.assertFalse(self.gate(m=dict(self.m,decoded_rgb_sha256=h('different')))['eligible'])
 def test_model_digest_and_signature_pin(self):
    self.assertFalse(self.gate(model={k:h('alternate') for k in MODELS})['eligible'])
    self.assertFalse(compatible(self.im,self.m,h('wrong'),self.r,digest(self.r),self.model)['eligible'])
    self.assertFalse(compatible(self.im,self.m,digest(self.m),self.r,h('wrong'),self.model)['eligible'])
 def test_no_registry_entry(self):
    r=dict(self.r,entries=[]);self.assertFalse(self.gate(r=r)['eligible'])
 def test_ambiguous_visual_profile(self):
    q=copy.deepcopy(self.r);q['entries'][1]['anchors']=copy.deepcopy(q['entries'][0]['anchors'])
    self.assertFalse(self.gate(r=q)['eligible'])
 def test_diagnostic_claim_without_build(self):
    r=dict(schema=diag.SCHEMA,scope='source_claim_diagnostic_only',source_kind='generated_diagnostic_fixture',model_binding=self.model,independently_reviewed_diagnostic_registry=True,registry_review_sha256=h('diagnostic_review'),entries=[dict(profile_id='A-diagnostic',claimed_set_id='fixture_current',layout_revision='fixture_diagnostic',published_from='2026-11-01',published_to='2026-12-31',reviewed_decoded_viewport=[640,360],diagnostic_profile_independently_reviewed=True,layout_review_sha256=h('diagnostic_layout'),anchors=anchors('A'))])
    a=dict(self.m,schema=diag.SCHEMA,scope=r['scope'],source_kind='generated_diagnostic_fixture',source_version_evidence_type='source_claim_title_and_publication_date',source_claim_evidence_sha256=h('title'),claimed_set_id='fixture_current',source_published_date='2026-12-20',reviewed_decoded_viewport=[640,360]);del a['build_independently_verified'];del a['layout_independently_verified'];del a['signature']
    b=dict(self.v,schema=diag.SCHEMA,scope=r['scope'],reviewed_decoded_viewport=[640,360]);del b['native_viewport']
    out=diag.gate(self.im,a,digest(a),b,digest(b),r,digest(r),self.model)
    self.assertTrue(out['eligible']);self.assertFalse(out['capture_build_verified']);self.assertFalse(out['qualification_allowed'])
    old=dict(a,source_published_date='2020-12-20');self.assertFalse(diag.gate(self.im,old,digest(old),b,digest(b),r,digest(r),self.model)['eligible'])
    self.assertFalse(compatible(self.im,a,digest(a),self.r,digest(self.r),self.model)['eligible'])
    actual=dict(a,source_kind='authorized_local_diagnostic_recording');self.assertFalse(diag.gate(self.im,actual,digest(actual),b,digest(b),r,digest(r),self.model)['eligible'])
if __name__=='__main__':unittest.main()
