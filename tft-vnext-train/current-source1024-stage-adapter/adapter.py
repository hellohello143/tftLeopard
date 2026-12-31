"""Optional current diagnostic stage-only adapter; never modifies baseline harness."""
from __future__ import annotations
import argparse,collections,hashlib,json,statistics,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
HARNESS=ROOT/'tft-vnext-train/current-screenshot-diagnostic/diagnostic.py'
ROUTE=ROOT/'tft-public-footage/native-direct/source1024-stage-diagnostic'
HARNESS_SHA='96e8635cb74f049dc4f9d1b8c91f8aedd47f7889d8bd7b2aaf9ead86dbb0403f'
PACKET_SHA='ad57f17c6d0e478eb41178a90fc46978b6394442d08dda25ea40d0e50e9f5572'
SCHEMA='current_source1024_stage_adapter/1';F='phase.round_raw'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def verify_pins():
    need(sha(HARNESS)==HARNESS_SHA,'frozen baseline harness changed')
    need(sha(ROUTE/'PUBLIC-FILES.json')==PACKET_SHA,'frozen source1024 route packet changed')
    m=json.loads((ROUTE/'PUBLIC-FILES.json').read_text())
    for a in m['files']:need(sha(ROUTE/a['path'])==a['sha256'],'frozen route file changed')
    for n,h in m['existing_workspace_dependencies'].items():need(sha(ROOT/n)==h,'frozen route dependency changed')
def load_modules():
    verify_pins();sys.path.insert(0,str(HARNESS.parent));import diagnostic as H
    sys.path.insert(0,str(ROUTE));import route1024 as R
    return H,R
def preflight(d,source,source_sha,review,sample_sha,baseline_aggregate_sha):
    need(d['route']=='as_delivered' and source['route']=='as_delivered','requires frozen as-delivered samples, no transformed640 alias')
    need(d['source_manifest_sha256']==source_sha,'source manifest mismatch')
    need(d['source_kind']==source['kind'] and d['source_kind'] in ('timestamped_screenshots','video_excerpt'),'source kind mismatch')
    need(isinstance(baseline_aggregate_sha,str) and len(baseline_aggregate_sha)==64 and all(c in '0123456789abcdef' for c in baseline_aggregate_sha) and review.get('baseline_aggregate_sha256')==baseline_aggregate_sha,'optional review missing already observed baseline aggregate pin')
    need(review.get('schema')==SCHEMA and review.get('sample_sha256')==sample_sha and review.get('source_manifest_sha256')==source_sha and review.get('frozen_route_packet_sha256')==PACKET_SHA,'optional review binding mismatch')
    need(review.get('independent_layout_and_complete_viewport_reviewed_before_optional_inference') is True and isinstance(review.get('reviewer_id'),str) and bool(review['reviewer_id'].strip()),'independent precommitted optional layout review missing')
    rr=review.get('frames');need(isinstance(rr,list) and len(rr)==len(d['frames']),'review membership incomplete')
    for frame,x in zip(d['frames'],rr):
        need(frame['occurrence_id']==x.get('occurrence_id'),'review occurrence mismatch')
        need(frame['analysis_raster_size']==[1024,576] and frame['original_viewport_size']==[1024,576],'requires exact complete source1024 viewport for every occurrence')
        b=frame['player_viewport_xyxy'];need(x.get('reviewed_original_player_viewport_xyxy')==b and b[2]-b[0]==1024 and b[3]-b[1]==576,'measured source viewport mismatch')
        need(x.get('complete_viewport_independently_reviewed') is True and x.get('current_set19_layout_independently_reviewed') is True and x.get('source_use_authorized_for_optional_diagnostic') is True,'per-occurrence independent viewport/layout/rights review missing')
        for k in ('viewport_measurement_evidence_sha256','layout_review_evidence_sha256','source_authorization_evidence_sha256','layout_gate_result_sha256'):
            need(isinstance(x.get(k),str) and len(x[k])==64 and all(c in '0123456789abcdef' for c in x[k]),'missing exact independent evidence pin '+k)
    return rr
def make_receipt(d,frame,x,index,im,R,reviewer):
    # The preparation harness already cropped the reviewed 1024x576 player
    # area without resampling. Local analysis coordinates start at (0,0).
    need(im.size==(1024,576) and im.mode=='RGB' and hashlib.sha256(im.tobytes()).hexdigest()==frame['analysis_rgb_sha256'],'analysis raster identity mismatch')
    rec=dict(schema=R.SCHEMA,source_scope='authorized_current_diagnostic',source_kind='authorized_local_diagnostic_static_preview' if d['source_kind']=='timestamped_screenshots' else 'authorized_local_diagnostic_recording',source_use_authorized=True,complete_viewport_independently_reviewed=True,layout_compatible_independently_reviewed=True,layout_scope='current_set19_diagnostic_only',source_claimed_set_id='19',reviewer_id=reviewer,decoded_rgb_sha256=R.rgb_digest(im),frame_sha256=frame['png_sha256'],asset_sha256=frame['full_source_sha256'],player_viewport_xyxy=[0,0,1024,576],route_code_sha256=sha(ROUTE/'route1024.py'),reference_geometry_code_sha256=sha(Path(R.old.__file__)))
    rec.update({k:x[k] for k in ('viewport_measurement_evidence_sha256','layout_review_evidence_sha256','source_authorization_evidence_sha256','layout_gate_result_sha256')})
    clock=frame['clock']
    if d['source_kind']=='timestamped_screenshots':
        need(clock['kind']=='displayed_playback_clock_not_pts','screenshot clock is not video PTS')
        rec.update(static_ordinal=index,pts=None,time_base=None)
    else:
        need(clock['kind']=='container_presentation_pts','recording PTS required')
        rec.update(pts=clock['pts'],time_base=clock['time_base'])
    return rec
def reviewed_inputs(directory,sample_sha,source_manifest,review_path,review_sha,baseline_aggregate_sha):
    H,R=load_modules();d,ims=H.load_samples(directory,sample_sha);source=H.read(source_manifest,d['source_manifest_sha256']);H.admit(source)
    rev=H.read(review_path,review_sha);rr=preflight(d,source,d['source_manifest_sha256'],rev,sample_sha,baseline_aggregate_sha)
    return H,R,d,ims,rev,rr
def predict(directory,sample_sha,source_manifest,review_path,review_sha,truth_sha,baseline_aggregate_sha,out):
    H,R,d,ims,rev,rr=reviewed_inputs(directory,sample_sha,source_manifest,review_path,review_sha,baseline_aggregate_sha)
    need(H.digest_ok(truth_sha) and not out.exists(),'frozen truth pin/new prediction output required')
    R.configure();rows=[]
    for i,(a,x,im) in enumerate(zip(d['frames'],rr,ims)):
        receipt=make_receipt(d,a,x,i,im,R,rev['reviewer_id']);t=time.perf_counter_ns();z=R.predict(im,receipt,R.digest(receipt));ms=(time.perf_counter_ns()-t)/1e6
        need(z['game_state'] is None and z['qualification_allowed'] is False,'unexpected stage candidate scope')
        f=z['fields'][F];roi=f['roi'];b=a['player_viewport_xyxy'];outer=None if roi is None else [roi[0]+b[0],roi[1]+b[1],roi[2]+b[0],roi[3]+b[1]]
        rows.append(dict(occurrence_id=a['occurrence_id'],analysis_rgb_sha256=a['analysis_rgb_sha256'],status=z['status'],elapsed_ms=ms,stage=f['value'],stage_roi_analysis=roi,stage_roi_original_player_source=outer,other_fields_supported=False))
    H.write(out,dict(schema=SCHEMA,route_packet_sha256=PACKET_SHA,sample_sha256=sample_sha,pre_frozen_truth_sha256=truth_sha,optional_review_sha256=review_sha,baseline_aggregate_sha256=baseline_aggregate_sha,rows=rows,candidate_only=True))
def score(directory,sample_sha,truth,truth_sha,baseline,baseline_sha,pred,pred_sha):
    H,R=load_modules();d,ims,g=H.validate_frozen(directory,sample_sha,truth,truth_sha);old=H.read(baseline,baseline_sha);new=H.read(pred,pred_sha)
    need(H.digest_ok(new.get('baseline_aggregate_sha256')),'missing optional paired baseline aggregate pin')
    need(old['schema']=='current_visual_predictions_v1' and old['candidate_only'] is True and new['schema']==SCHEMA and new['candidate_only'] is True and new['route_packet_sha256']==PACKET_SHA,'prediction scope mismatch')
    need(old['sample_sha256']==new['sample_sha256']==sample_sha and old['pre_frozen_truth_sha256']==new['pre_frozen_truth_sha256']==truth_sha,'paired baseline/optional binding mismatch')
    need(d['route']=='as_delivered' and all(x['analysis_raster_size']==x['original_viewport_size']==[1024,576] for x in d['frames']),'mixed/nonexact source1024 or transformed sample')
    need(len(d['frames'])==len(old['rows'])==len(new['rows'])==len(g['frames']),'paired membership mismatch')
    c=collections.defaultdict(collections.Counter)
    for a,t,o,n in zip(d['frames'],g['frames'],old['rows'],new['rows']):
        need(a['occurrence_id']==t['occurrence_id']==o['occurrence_id']==n['occurrence_id'] and a['analysis_rgb_sha256']==o['analysis_rgb_sha256']==n['analysis_rgb_sha256'],'paired frame binding mismatch')
        need(n.get('other_fields_supported') is False,'stage-only route cannot score other fields')
        for arm,value in [('baseline_stage',o['fields'][F]),('optional_source1024_stage',n['stage'])]:c[arm][H.score_status(F,t['fields'][F],value)]+=1
    return dict(schema=SCHEMA,scope='disclosed_current_stage_regression_only',sample_sha256=sample_sha,truth_sha256=truth_sha,baseline_prediction_sha256=baseline_sha,baseline_aggregate_sha256=new['baseline_aggregate_sha256'],optional_prediction_sha256=pred_sha,occurrences=len(ims),stage_field_counts={k:dict(v) for k,v in c.items()},level_gold_not_evaluated_by_optional_route=True,qualification=False,training=False,source_group_independence_claimed=False,optional_stage_only_predecoded_single_pass_ms=dict(median=statistics.median([a['elapsed_ms'] for a in new['rows']]),maximum=max(a['elapsed_ms'] for a in new['rows'])))
def main():
    a=argparse.ArgumentParser();a.add_argument('action',choices=('predict','diagnose'))
    for k in ('directory','source-manifest','review-path','out'):a.add_argument('--'+k,type=Path,required=True)
    for k in ('sample-sha','review-sha','truth-sha','baseline-aggregate-sha'):a.add_argument('--'+k,required=True)
    a.add_argument('--truth',type=Path);a.add_argument('--baseline',type=Path);a.add_argument('--baseline-sha');a.add_argument('--baseline-aggregate',type=Path);x=a.parse_args()
    if x.action=='predict':
        need(x.truth is None and x.baseline is None and x.baseline_aggregate is None,'prediction process must not receive reference/baseline paths')
        predict(x.directory,x.sample_sha,x.source_manifest,x.review_path,x.review_sha,x.truth_sha,x.baseline_aggregate_sha,x.out);return
    need(x.truth is not None and x.baseline is not None and x.baseline_sha and x.baseline_aggregate is not None,'frozen truth, baseline predictions and aggregate receipts required')
    H,_=load_modules();H.validate_frozen(x.directory,x.sample_sha,x.truth,x.truth_sha)
    baseline=H.read(x.baseline,x.baseline_sha);need(baseline['schema']=='current_visual_predictions_v1' and baseline['sample_sha256']==x.sample_sha and baseline['pre_frozen_truth_sha256']==x.truth_sha and baseline['candidate_only'] is True,'baseline must already be frozen and scored separately')
    agg=H.read(x.baseline_aggregate,x.baseline_aggregate_sha)
    need(agg['schema']=='current_visual_short_aggregate_v1' and agg['sample_sha256']==x.sample_sha and agg['truth_sha256']==x.truth_sha and agg['prediction_sha256']==x.baseline_sha and agg['qualification'] is False,'baseline aggregate not scored/bound')
    reviewed_inputs(x.directory,x.sample_sha,x.source_manifest,x.review_path,x.review_sha,x.baseline_aggregate_sha)
    need(not x.out.exists(),'optional diagnostic output must be new');x.out.mkdir(mode=0o700);p=x.out/'private-stage-predictions.json'
    cmd=[sys.executable,'-B',str(__file__),'predict','--directory',str(x.directory),'--sample-sha',x.sample_sha,'--source-manifest',str(x.source_manifest),'--review-path',str(x.review_path),'--review-sha',x.review_sha,'--truth-sha',x.truth_sha,'--baseline-aggregate-sha',x.baseline_aggregate_sha,'--out',str(p)]
    subprocess.run(cmd,check=True,timeout=120)
    result=score(x.directory,x.sample_sha,x.truth,x.truth_sha,x.baseline,x.baseline_sha,p,sha(p));H.write(x.out/'aggregate.json',result);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
