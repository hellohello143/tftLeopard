"""Synthetic receipt contracts only; no model inference or real source access."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from PIL import Image
import adapter as a
H,R=a.load_modules()
def h(t):return hashlib.sha256(str(t).encode()).hexdigest()
class Tests(unittest.TestCase):
 def setUp(self):
    self.src=dict(scope=H.SCOPE,kind='timestamped_screenshots',rights={'authorized_local_visual_source':True,'private_diagnostic':True,'training':False,'qualifying_evaluation':False,'redistribution':False},game={'platform':'global_pc','set':19,'capture_date':'2026-12-28','patch':None,'patch_status':'unknown'},route='as_delivered',declared_source_family='fixture',frames=[])
    self.im=Image.new('RGB',(1024,576),(50,70,90))
    self.row=dict(source_kind='timestamped_screenshots',occurrence_id=h('occ'),full_source_sha256=h('asset'),png_sha256=h('png'),analysis_rgb_sha256=hashlib.sha256(self.im.tobytes()).hexdigest(),analysis_raster_size=[1024,576],original_viewport_size=[1024,576],player_viewport_xyxy=[10,10,1034,586],clock={'kind':'displayed_playback_clock_not_pts'})
    self.d=dict(route='as_delivered',source_manifest_sha256=h('source'),source_kind='timestamped_screenshots',frames=[self.row])
    self.rev=dict(schema=a.SCHEMA,baseline_aggregate_sha256=h('aggregate'),sample_sha256=h('sample'),source_manifest_sha256=h('source'),frozen_route_packet_sha256=a.PACKET_SHA,independent_layout_and_complete_viewport_reviewed_before_optional_inference=True,reviewer_id='generated_fixture',frames=[dict(occurrence_id=self.row['occurrence_id'],reviewed_original_player_viewport_xyxy=self.row['player_viewport_xyxy'],complete_viewport_independently_reviewed=True,current_set19_layout_independently_reviewed=True,source_use_authorized_for_optional_diagnostic=True,viewport_measurement_evidence_sha256=h('geometry'),layout_review_evidence_sha256=h('layout'),source_authorization_evidence_sha256=h('rights'),layout_gate_result_sha256=h('diagnostic_gate'))])
 def check(self):return a.preflight(self.d,self.src,h('source'),self.rev,h('sample'),h('aggregate'))
 def test_exact_measured_1024(self):
    v=self.check();q=a.make_receipt(self.d,self.row,v[0],0,self.im,R,self.rev['reviewer_id'])
    self.assertEqual(q['player_viewport_xyxy'],[0,0,1024,576]);self.assertIsNone(q['pts']);self.assertIsNone(q['time_base']);self.assertEqual(q['static_ordinal'],0)
    self.assertIsNone(R.gate(self.im,q,R.digest(q)))
 def test_transformed_and_mixed_width_refused(self):
    self.d['route']='resize640_opt_in'
    with self.assertRaises(ValueError):self.check()
    self.d['route']='as_delivered';self.row['analysis_raster_size']=[640,360]
    with self.assertRaises(ValueError):self.check()
 def test_unmeasured_or_wrong_layout(self):
    self.rev['frames'][0]['reviewed_original_player_viewport_xyxy']=[0,0,1024,576]
    with self.assertRaises(ValueError):self.check()
    self.rev['frames'][0]['reviewed_original_player_viewport_xyxy']=self.row['player_viewport_xyxy'];self.rev['frames'][0]['current_set19_layout_independently_reviewed']=False
    with self.assertRaises(ValueError):self.check()
 def test_no_review_or_wrong_packet(self):
    self.rev['frozen_route_packet_sha256']=h('wrong')
    with self.assertRaises(ValueError):self.check()
 def test_missing_baseline_aggregate_pin(self):
    self.rev['baseline_aggregate_sha256']=h('wrong')
    with self.assertRaises(ValueError):self.check()
 def test_no_invented_pts(self):
    self.d['source_kind']='video_excerpt';self.row['clock']={'kind':'container_presentation_pts','pts':125,'time_base':[1,60]}
    q=a.make_receipt(self.d,self.row,self.rev['frames'][0],0,self.im,R,self.rev['reviewer_id']);self.assertEqual((q['pts'],q['time_base']),(125,[1,60]));self.assertNotIn('static_ordinal',q)
 def test_typed_stage_only_scoring(self):
    # Build two manifest-bound synthetic screenshot PNGs solely to exercise
    # receipt/label binding. Never invoke actual model.
    with tempfile.TemporaryDirectory() as td:
        b=Path(td);src=copy.deepcopy(self.src)
        for n in range(2):
            p=b/f'{n}.png';Image.new('RGB',(1044,596),(32+n,64,80)).save(p)
            src['frames'].append(dict(file=p.name,sha256=H.sha_file(p),player_viewport_xyxy=[10,10,1034,586],requested_playback_ms=1000+n*1000,observed_playback_ms=1000+n*1000,observed_uncertainty_ms=500,display_confirmed_settled=True))
        sp=b/'source.json';H.write(sp,src);dir_=b/'samples';samples=H.prepare(sp,b,dir_);ss=samples['sample_sha256'];d=H.read(dir_/'samples.json',ss)
        rev=H.read(dir_/'review-template.json');rev['reviewer']='fixture_only'
        for n,x in enumerate(rev['frames']):
            for f in H.FIELDS:x['fields'][f]=dict(status='hidden',value=None,roi_xyxy=None,reason='fictional fixture')
            x['fields']['economy.gold']=dict(status='readable',value=10,roi_xyxy=[1,1,9,9],reason='fixture only not scored by stage adapter')
            if n==0:x['fields'][a.F]=dict(status='readable',value='3-2',roi_xyxy=[3,3,11,11],reason='fictional value')
        rp=b/'review.json';H.write(rp,rev);tp=b/'truth.json';t=H.freeze(dir_,ss,rp,tp);ts=t['truth_sha256']
        old=[];new=[]
        for n,x in enumerate(d['frames']):
            common=dict(occurrence_id=x['occurrence_id'],analysis_rgb_sha256=x['analysis_rgb_sha256'],status='mock',elapsed_ms=1.)
            old.append(common|{'fields':{a.F:None,'economy.gold':None,'lobby.level':None}})
            new.append(common|{'stage':'3-2' if n==0 else None,'other_fields_supported':False})
        op=b/'baseline.json';np=b/'optional.json'
        H.write(op,dict(schema='current_visual_predictions_v1',sample_sha256=ss,pre_frozen_truth_sha256=ts,candidate_only=True,rows=old))
        H.write(np,dict(schema=a.SCHEMA,sample_sha256=ss,pre_frozen_truth_sha256=ts,candidate_only=True,route_packet_sha256=a.PACKET_SHA,baseline_aggregate_sha256=h('aggregate'),rows=new))
        z=a.score(dir_,ss,tp,ts,op,H.sha_file(op),np,H.sha_file(np));self.assertTrue(z['level_gold_not_evaluated_by_optional_route']);self.assertEqual(z['stage_field_counts']['baseline_stage'],{'abstain_readable':1,'hidden_withheld':1});self.assertEqual(z['stage_field_counts']['optional_source1024_stage'],{'correct':1,'hidden_withheld':1});self.assertFalse(z['qualification'])
if __name__=='__main__':unittest.main()
