"""Generated local fixtures only, never actual source or model weights."""
import copy,hashlib,json,os,tempfile,unittest,subprocess,py_compile,platform,importlib.metadata
from pathlib import Path
from PIL import Image,PngImagePlugin
from local_hud_benchmark_v2 import *
class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name).resolve();self.addCleanup(self.tmp.cleanup)
        self.asset=self.raw('recording.fixture',b'GENERATED NO MEDIA');self.permission=self.raw('permission.fixture',b'fixture')
        self.timestamp=self.raw('timestamp.fixture',b'fixture timestamp')
        self.permission_receipt=self.doc('permission-receipt.json',dict(schema=SCHEMA,asset_sha256=self.asset['sha256'],private_evaluation_permitted=True,reviewed_permission=True,reviewer_id='fixture-permission-reviewer',evidence_document=self.permission))
        self.rights=self.doc('rights.json',dict(schema=SCHEMA,assets=[dict(asset=self.asset,kind='generated_fixture_sequence',private_evaluation_permitted=True,reviewed_permission=True,permission_evidence=self.permission_receipt)]))
        self.frames=[]
        for i in range(2):
            f=self.base/f'frame{i}.png';a=Image.new('RGB',(16,10),(25+i,30,40));a.save(f);self.frames.append(dict(raster=self.r(f.name),decoded_rgb_sha256=hashlib.sha256(a.tobytes()).hexdigest(),native_size=[16,10],native_dimensions_verified=True,asset_sha256=self.asset['sha256'],pts=i,time_base=[1,60],source_frame_pts_verified=True,timestamp_evidence=self.timestamp,match_id='fixture-match',creator_player_group='fixture-player',capture_session='fixture-session',patch='fixture-patch',layout='fixture-layout',primary_scene='planning'))
        for i,r in enumerate(self.frames):r['timestamp_evidence']=self.make_timestamp_receipt(r,i)
        self.sel=self.make_selection(self.frames)
        self.exp=self.make_exposure(self.frames)
        self.source=self.make_source(self.frames,self.sel)
        code="""def predict(im):
    p=im.getpixel((0,0))[0]
    vals=('2-1',5,0) if p==25 else ('2-2',None,8)
    fields={}
    for f,v in zip(('phase.round_raw','lobby.level','economy.gold'),vals):fields[f]={'value':v,'roi':[0,0,1,1] if v is not None else None,'attempts':[]}
    return {'status':'research_candidate_only','game_state':None,'fields':fields}
"""
        self.entry=self.raw('entry.py',code.encode());self.art=self.raw('fixture_model.json',b'{}');self.model=self.doc('model.json',dict(schema=SCHEMA,frozen_before_predictions=True,trusted_local_offline_entrypoint=True,reviewed_dependency_pins=True,code_files=[self.entry],artifact_files=[self.art],entrypoint=self.entry,predict_function='predict',configure_function=None,runtime_versions={'python':platform.python_version(),'packages':{'Pillow':importlib.metadata.version('Pillow')}}));self.truth=self.make_truth()
    def r(self,n):return dict(file=n,sha256=sha(self.base/n))
    def raw(self,n,b):(self.base/n).write_bytes(b);return self.r(n)
    def doc(self,n,d):return self.raw(n,json.dumps(d,sort_keys=True).encode())
    def make_timestamp_receipt(self,r,i):return self.doc('timestamp-receipt-'+str(i)+'.json',dict(schema=SCHEMA,source_frame=receipt_key(r),native_dimensions_verified=True,source_frame_pts_verified=True,reviewer_id='fixture-time-reviewer',evidence_document=self.timestamp))
    def inv(self,frames,scope=FIXTURE):return inventory_digest(dict(source_scope=scope,rights_ledger=self.rights,frames=frames))
    def make_selection(self,frames,scope=FIXTURE):return self.doc('selection.json',dict(schema=SCHEMA,locked_before_predictions=True,reviewer_id='fixture-selector',source_inventory_sha256=self.inv(frames,scope),ordered_source_sha256=[x['raster']['sha256'] for x in frames]))
    def make_exposure(self,frames,scope=FIXTURE):return self.doc('exposure.json',dict(schema=SCHEMA,reviewer_id='fixture-exposure-reviewer',source_inventory_sha256=self.inv(frames,scope),reviewer_verified=True,match_identity_verified=True,creator_player_session_ancestry_verified=True))
    def make_source(self,frames,sel,scope=FIXTURE,refresh_exposure=True):
        if refresh_exposure:self.exp=self.make_exposure(frames,scope)
        return self.doc('source.json',dict(schema=SCHEMA,source_scope=scope,rights_ledger=self.rights,selection_plan=sel,split_exposure_audit=self.exp,frames=frames))
    def make_truth(self,same_reviewer=False,invalid_consensus=False):
        rr=[]
        for i,fr in enumerate(self.frames):
            for f,v in zip(FIELDS,('2-1',5,0) if i==0 else ('2-2',None,8)):
                rr.append(dict(source_sha256=fr['raster']['sha256'],field=f,status='readable' if v is not None else 'hidden',value=v,bbox=[0,0,1,1] if v is not None else None))
        r1=copy.deepcopy(rr);r2=copy.deepcopy(rr);r2[-1].update(value=9);rr[-1].update(status='unknown',value=None,bbox=None)
        if invalid_consensus:rr[-1].update(status='readable',value=8,bbox=[0,0,1,1])
        def table(name,rows):return dict(schema=SCHEMA,source_manifest_sha256=self.source['sha256'],reviewed_before_predictions=True,reviewer_id=name,rows=rows)
        a=self.doc('rater-a.json',table('A',r1));b=self.doc('rater-b.json',table('A' if same_reviewer else 'B',r2))
        return self.doc('truth.json',table('consensus',rr)|dict(rater1=a,rater2=b))
    def run_predict(self):
        self.out=self.base/'pred.json';self.pred_sha=predict_phase(self.base,self.source['file'],self.source['sha256'],self.model['file'],self.model['sha256'],self.truth['sha256'],2,1,self.out);return self.pred_sha
    def run_score(self,**kw):return score_phase(self.base,self.source['file'],self.source['sha256'],self.model['file'],self.model['sha256'],self.truth['file'],self.truth['sha256'],'pred.json',self.pred_sha,self.base/'report.json',**kw)
    def test_blind_prediction_and_separate_score(self):
        saved={n:(self.base/n).read_bytes() for n in ('truth.json','rater-a.json','rater-b.json')}
        for n in saved:(self.base/n).unlink()
        self.run_predict()
        for n,b in saved.items():(self.base/n).write_bytes(b)
        self.run_score();r=read(self.base/'report.json');a=r['aggregate_report'];self.assertFalse(r['gate_result']['qualified']);self.assertEqual(a['by_field'][FIELDS[2]]['unknown_emitted'],1);self.assertEqual(a['by_field'][FIELDS[2]]['hidden_emitted'],0);self.assertEqual(a['warm_full_frame_timing']['calls_per_source_frame_histogram'],{'2':2});self.assertEqual(a['by_field'][FIELDS[0]]['correct'],2);self.assertEqual(a['by_field'][FIELDS[1]]['hidden_withheld'],1)
        for fr in self.frames:self.assertNotIn(fr['raster']['sha256'],(self.base/'report.json').read_text())
        self.assertEqual(os.stat(self.out).st_mode & 0o777,0o600)
    def test_corrupt_frame_rejected(self):
        (self.base/'frame0.png').write_bytes(b'bad')
        with self.assertRaises(ValueError):self.run_predict()
    def test_corrupt_model_rejected(self):
        (self.base/'entry.py').write_bytes(b'bad')
        with self.assertRaises(ValueError):self.run_predict()
    def test_duplicate_timestamp_rejected(self):
        rows=copy.deepcopy(self.frames);rows[1]['pts']=0;rows[1]['timestamp_evidence']=self.make_timestamp_receipt(rows[1],1);self.source=self.make_source(rows,self.make_selection(rows))
        with self.assertRaises(ValueError):self.run_predict()
    def test_rgb_duplicate_different_file_rejected(self):
        rows=copy.deepcopy(self.frames);q=self.base/'duplicate.png';info=PngImagePlugin.PngInfo();info.add_text('x','different bytes')
        with Image.open(self.base/'frame0.png') as i:i.save(q,pnginfo=info)
        rows[1]['raster']=self.r(q.name);rows[1]['decoded_rgb_sha256']=rows[0]['decoded_rgb_sha256'];rows[1]['timestamp_evidence']=self.make_timestamp_receipt(rows[1],1);self.source=self.make_source(rows,self.make_selection(rows))
        with self.assertRaises(ValueError):self.run_predict()
    def test_unverified_native_or_pts(self):
        for k in ('native_dimensions_verified','source_frame_pts_verified'):
            rows=copy.deepcopy(self.frames);rows[0][k]=False;self.source=self.make_source(rows,self.make_selection(rows))
            with self.assertRaises(ValueError):self.run_predict()
    def test_static_scope_refused(self):
        self.source=self.make_source(self.frames,self.sel,'published_static_previews')
        with self.assertRaises(ValueError):self.run_predict()
    def test_truth_disagreement_cannot_be_reconstructed(self):
        self.truth=self.make_truth(invalid_consensus=True);self.run_predict()
        with self.assertRaises(ValueError):self.run_score()
    def test_duplicate_rater_rejected(self):
        self.truth=self.make_truth(same_reviewer=True);self.run_predict()
        with self.assertRaises(ValueError):self.run_score()
    def test_prediction_bundle_truth_hash_binding(self):
        self.run_predict();self.truth=self.make_truth(invalid_consensus=True)
        with self.assertRaises(ValueError):self.run_score()
    def test_timing_scope_review_mismatch(self):
        self.run_predict();x=self.doc('timing-review.json',dict(schema=SCHEMA,prediction_bundle_sha256='f'*64,timing_trace_sha256='f'*64))
        with self.assertRaises(ValueError):self.run_score(timing_review=x['file'],timing_review_sha=x['sha256'])
    def test_invalid_timing_repeat(self):
        self.run_predict();q=read(self.out);q['timing_trace'].pop();q['timing_trace_sha256']=digest(q['timing_trace']);self.out.unlink();self.pred_sha=write_private(self.base,self.out,q)
        with self.assertRaises(ValueError):self.run_score()
    def test_traversal_and_symlink_fail_closed(self):
        with self.assertRaises(ValueError):ref_checked(self.base,{'file':'../else','sha256':'a'*64})
        with self.assertRaises(ValueError):ref_checked(self.base,{'file':'/etc/passwd','sha256':'a'*64})
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'x';src.write_text('x');(self.base/'sym').symlink_to(src)
            with self.assertRaises(ValueError):ref_checked(self.base,{'file':'sym','sha256':sha(src)})
    def test_unauthorized_rights_refused(self):
        q=read(self.base/'rights.json');q['assets'][0]['private_evaluation_permitted']=False;self.rights=self.doc('rights.json',q);self.source=self.make_source(self.frames,self.make_selection(self.frames))
        with self.assertRaises(ValueError):self.run_predict()
    def test_output_path_exclusive_and_confined(self):
        p=self.base/'exists.json';p.write_text('keep')
        with self.assertRaises(FileExistsError):write_private(self.base,p,{'unsafe':False})
        self.assertEqual(p.read_text(),'keep')
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):write_private(self.base,Path(d)/'outside.json',{})
    def test_explicit_fixture_timing_attestation_never_qualifies(self):
        self.run_predict();pred=read(self.out);x=self.doc('timing-review.json',dict(schema=SCHEMA,prediction_bundle_sha256=self.pred_sha,timing_trace_sha256=pred['timing_trace_sha256'],source_manifest_sha256=self.source['sha256'],model_lock_sha256=self.model['sha256'],reviewer_id='fixture timing reviewer',independent_review=True,device='cpu',actual_cpu_threads=1,timing_provenance_evidence=self.timestamp,full_frame_scene_layout_ocr_fusion_timed=True,all_attempted_fields_included=True,same_model_scope_verified=True,balanced_trace_verified=True));self.run_score(timing_review=x['file'],timing_review_sha=x['sha256']);r=read(self.base/'report.json');self.assertFalse(r['gate_result']['qualified']);self.assertFalse(r['aggregate_report']['full_frame_scene_layout_ocr_fusion_timed'])
    def test_selection_and_exposure_bound_to_full_inventory(self):
        rows=copy.deepcopy(self.frames);rows[0]['patch']='different-patch';self.source=self.make_source(rows,self.sel)
        with self.assertRaisesRegex(ValueError,'inventory mismatch'):self.run_predict()
        self.exp=self.make_exposure(self.frames);self.source=self.make_source(rows,self.make_selection(rows),refresh_exposure=False)
        with self.assertRaisesRegex(ValueError,'inventory mismatch'):self.run_predict()
    def test_timestamp_receipt_wrong_rational_pts(self):
        rows=copy.deepcopy(self.frames);rows[1]['pts']=8;self.source=self.make_source(rows,self.make_selection(rows))
        with self.assertRaisesRegex(ValueError,'timestamp receipt not bound'):self.run_predict()
    def test_permission_receipt_wrong_asset(self):
        pr=read(self.base/'permission-receipt.json');pr['asset_sha256']='a'*64
        q=read(self.base/'rights.json');q['assets'][0]['permission_evidence']=self.doc('permission-receipt.json',pr);self.rights=self.doc('rights.json',q);self.source=self.make_source(self.frames,self.make_selection(self.frames))
        with self.assertRaisesRegex(ValueError,'permission receipt not bound'):self.run_predict()
    def test_duplicate_json_keys_and_nonfinite(self):
        for text in ('{"schema":"a","schema":"b"}','{"n":NaN}'):
            self.raw('ambiguous.json',text.encode())
            with self.assertRaises(ValueError):read(self.base/'ambiguous.json')
    def test_runtime_version_mismatch_refused(self):
        q=read(self.base/'model.json');q['runtime_versions']['packages']['Pillow']='not-real';self.model=self.doc('model.json',q)
        with self.assertRaisesRegex(ValueError,'runtime package version mismatch'):self.run_predict()
    def update_entry(self,text,extra=None):
        self.entry=self.raw('entry.py',text.encode());q=read(self.base/'model.json');q['entrypoint']=self.entry;q['code_files']=[self.entry]+(extra or []);self.model=self.doc('model.json',q)
    def test_unpinned_local_python_dependency_refused(self):
        text=(self.base/'entry.py').read_text();self.raw('helper.py',b'X=1');self.update_entry('import helper\n'+text)
        with self.assertRaisesRegex(ValueError,'unpinned local dependency'):self.run_predict()
    def test_pinned_local_loader_ignores_stale_timestamp_pyc(self):
        text=(self.base/'entry.py').read_text();h=self.base/'helper.py'
        self.raw('helper.py',b'OFFSET=9\n');st=h.stat();py_compile.compile(str(h),doraise=True);self.raw('helper.py',b'OFFSET=0\n');os.utime(h,ns=(st.st_atime_ns,st.st_mtime_ns))
        new='import helper\n'+text.replace("p=im.getpixel((0,0))[0]","p=im.getpixel((0,0))[0]+helper.OFFSET");self.update_entry(new,[self.r('helper.py')]);self.run_predict();self.run_score();r=read(self.base/'report.json');self.assertEqual(r['aggregate_report']['by_field'][FIELDS[0]]['correct'],2)
    def test_documented_cli_two_phase(self):
        runner=Path(__file__).resolve().parent/'local_hud_benchmark_v2.py';common=['--base',str(self.base),'--source-manifest',self.source['file'],'--source-sha256',self.source['sha256'],'--model-manifest',self.model['file'],'--model-sha256',self.model['sha256'],'--truth-sha256',self.truth['sha256']]
        out=self.base/'pred.json';saved={n:(self.base/n).read_bytes() for n in ('truth.json','rater-a.json','rater-b.json')}
        for n in saved:(self.base/n).unlink()
        r=subprocess.run([sys.executable,'-B',str(runner),'predict',*common,'--repeat','2','--threads','1','--out',str(out)],check=True,capture_output=True,text=True);pred=json.loads(r.stdout)['output_sha256'];self.assertEqual(pred,sha(out))
        for n,b in saved.items():(self.base/n).write_bytes(b)
        report=self.base/'report.json';r=subprocess.run([sys.executable,'-B',str(runner),'score',*common,'--truth-manifest','truth.json','--prediction','pred.json','--prediction-sha256',pred,'--out',str(report)],check=True,capture_output=True,text=True);self.assertEqual(json.loads(r.stdout)['output_sha256'],sha(report));self.assertFalse(read(report)['gate_result']['qualified'])
    def test_explicit_truth_hash_cannot_be_prediction_input(self):
        q=read(self.base/'model.json');q['artifact_files'].append(self.truth);self.model=self.doc('model.json',q)
        with self.assertRaisesRegex(ValueError,'truth digest may not be a prediction input'):self.run_predict()
    def test_output_symlink_and_invalid_payload(self):
        target=self.base/'uncreated.json';link=self.base/'out-link';link.symlink_to(target)
        with self.assertRaisesRegex(ValueError,'symlink'):write_private(self.base,link,{})
        self.assertFalse(target.exists())
        realdir=self.base/'real';realdir.mkdir();dirlink=self.base/'dir-link';dirlink.symlink_to(realdir,target_is_directory=True)
        with self.assertRaisesRegex(ValueError,'symlink'):write_private(self.base,dirlink/'x.json',{})
        bad=self.base/'bad.json'
        with self.assertRaises(ValueError):write_private(self.base,bad,{'x':float('nan')})
        self.assertFalse(bad.exists())
    def test_unsupported_viewport_no_fabrication(self):
        q={'status':'unsupported_viewport','game_state':None,'fields':{f:{'value':None,'roi':None,'attempts':[]} for f in FIELDS}};self.assertIsNone(result_signature(q,[16,10])[FIELDS[0]]['value'])
        q['fields'][FIELDS[1]].update(value=5,roi=[0,0,1,1])
        with self.assertRaises(ValueError):result_signature(q,[16,10])
if __name__=='__main__':unittest.main()
