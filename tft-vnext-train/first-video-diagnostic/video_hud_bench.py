"""Short offline, video-only HUD diagnostic; no match qualification or inference timeline."""
import argparse
import hashlib
import io
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from fractions import Fraction
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tft-intelligence/workstreams/vision'))
from vision import samples
FIELDS=('phase.round_raw','lobby.level','economy.gold')
WORKER=ROOT/'tft-public-footage/native-direct/native720_stage_track_v1_frozen.py'
MAX_SOURCE=512*1024*1024
SCOPE='historical_noncommercial_video_only_excerpt_diagnostic'
FIXTURE='generated_silent_fixture_plumbing_only'


def need(ok,m):
    if not ok:raise ValueError(m)
def sha(v):return hashlib.sha256(v).hexdigest()
def sha_file(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def write(p,v):
    p=Path(p);need(not p.exists(),'output must not overwrite prior artifact')
    with p.open('x') as f:json.dump(v,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n')
def read(p,h):
    raw=Path(p).read_bytes();need(sha(raw)==h,'pinned artifact bytes changed')
    def pars(pairs):
        out={}
        for k,v in pairs:need(k not in out,'duplicate JSON key');out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pars,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def frac(t):return [t.numerator,t.denominator]
def native_probe(path):
    raw=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file','-show_entries','stream=index,codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,r_frame_rate,time_base,nb_frames,duration:format=duration,size','-of','json',str(path.resolve())],capture_output=True,check=True,timeout=30).stdout
    x=json.loads(raw)
    need(len(x.get('streams',[]))==1 and x['streams'][0].get('codec_type')=='video','exactly one video stream and no audio/other stream required')
    s=x['streams'][0];need(s.get('width',0)>0 and s.get('height',0)>0 and float(x['format']['duration'])>0,'invalid media probe')
    return x


def prepare(video,source_sha,source_manifest,source_manifest_sha,out,duration=12,cadence_ms=1000,start_seconds=0):
    need(type(duration) is int and 1<=duration<=20 and type(cadence_ms) is int and 250<=cadence_ms<=2000 and type(start_seconds) is int and 0<=start_seconds<=120,'short bounded sample workload required')
    doc=read(source_manifest,source_manifest_sha)
    need(doc['scope'] in (SCOPE,FIXTURE) and doc['source_sha256']==source_sha and doc['asserted_video_only_noncommercial_local_diagnostic'] is True
         and doc['training_or_qualification_authorized'] is False,'source manifest scope/hash mismatch')
    need(video.is_file() and video.stat().st_size<=MAX_SOURCE and sha_file(video)==source_sha,'source bytes mismatch or source too large')
    need(not out.exists(),'new output dir required');out.mkdir(mode=0o700)
    frames=[];next_boundary=None;first=None;prior=None;origin=None
    with tempfile.TemporaryDirectory(prefix='tft-video-local-diagnostic-') as td:
        snap=Path(td)/('source'+video.suffix.lower());shutil.copyfile(video,snap)
        need(sha_file(snap)==source_sha,'snapshot bytes mismatch')
        p=native_probe(snap)
        t0=time.perf_counter_ns()
        with closing(samples(snap,cadence_ms/1000)) as sequence:
            for n,(pts,tb,im) in enumerate(sequence):
                t=pts*tb
                need(prior is None or t>prior,'nonmonotone presentation sample')
                prior=t
                if origin is None:origin=t
                if t-origin<start_seconds:continue
                if first is None:first=t
                if t-first>=duration:
                    next_boundary=t;break
                need(len(frames)<81,'sample bound exceeded')
                rgb=im.convert('RGB');f=f'f{n:04d}.png';rgb.save(out/f)
                frames.append({'file':f,'pts':pts,'time_base':frac(tb),'pts_seconds':frac(t),'frame_size':list(im.size),'png_sha256':sha_file(out/f),'native_rgb_sha256':sha(rgb.tobytes())})
        decode_ms=(time.perf_counter_ns()-t0)/1e6
    need(frames and sha_file(video)==source_sha,'source changed or empty selected samples')
    times=[Fraction(*r['pts_seconds']) for r in frames]
    for i,r in enumerate(frames):
        nxt=times[i+1] if i+1<len(times) else next_boundary
        r['sample_weight_seconds']=frac(min(nxt,first+duration)-times[i]) if nxt is not None else None
    receipt={'schema':'tftleopard-short-video-sample/1','scope':doc['scope'],'source_sha256':source_sha,'source_manifest_sha256':source_manifest_sha,
             'requested_duration_seconds':duration,'requested_cadence_ms':cadence_ms,'requested_start_seconds':start_seconds,'actual_stream_probe':p,
             'source_clock':'container_presentation_only','frame_sampling_and_png_export_wall_ms':decode_ms,
             'first_sample_pts_seconds':frac(first),'next_excluded_boundary_pts_seconds':frac(next_boundary) if next_boundary is not None else None,
             'model_not_loaded_during_extraction':True,'frames':frames}
    write(out/'sample.json',receipt);return receipt


def frozen_samples(sample_dir,sample_sha):
    q=read(sample_dir/'sample.json',sample_sha);need(q['schema']=='tftleopard-short-video-sample/1','sample receipt mismatch')
    ims=[]
    for row in q['frames']:
        name=row['file'];need(name.startswith('f') and name.endswith('.png') and '/' not in name and '\\' not in name,'unsafe raster filename')
        path=sample_dir/name;need(sha_file(path)==row['png_sha256'],'sample PNG byte mismatch')
        with Image.open(path) as im:
            need(im.format=='PNG' and im.mode=='RGB' and list(im.size)==row['frame_size'],'sample shape mismatch')
            rgb=im.copy();need(sha(rgb.tobytes())==row['native_rgb_sha256'],'sample native RGB mismatch')
        ims.append(rgb)
    return q,ims


def predict(sample_dir,sample_sha,model_sha,truth_sha,out):
    # Explicit truth commitment only; this process never opens a label file.
    need(len(truth_sha)==64 and all(c in '0123456789abcdef' for c in truth_sha),'pre-frozen label digest required')
    need(sha_file(WORKER)==model_sha,'frozen stage-track entrypoint pin differs')
    q,ims=frozen_samples(sample_dir,sample_sha)
    need(all(im.size==(1280,720) for im in ims),'frozen native720 model not supported for this decoded resolution')
    sys.path.insert(0,str(WORKER.parent))
    t=time.perf_counter_ns()
    import native720_stage_track_v1_frozen as model
    worker=model.configure();setup_ms=(time.perf_counter_ns()-t)/1e6
    preds=[];clock=time.perf_counter_ns()
    for i,(row,im) in enumerate(zip(q['frames'],ims)):
        t=time.perf_counter_ns();r=worker(im);ms=(time.perf_counter_ns()-t)/1e6
        # Retain source-local field outputs; never game-state truth.
        need(r.get('status') in ('research_candidate_only','unsupported_viewport'),'unexpected predictor scope')
        need(set(r['fields'])==set(FIELDS),'unexpected predictor fields')
        preds.append({'file':row['file'],'png_sha256':row['png_sha256'],'pts':row['pts'],'time_base':row['time_base'],
                      'latency_ms':ms,'status':r['status'],'fields':{f:{'value':r['fields'][f].get('value'),'roi':r['fields'][f].get('roi'),'reason':r['fields'][f].get('reason')} for f in FIELDS}})
    total=(time.perf_counter_ns()-clock)/1e6
    report={'schema':'tftleopard-short-video-predictions/1','sample_sha256':sample_sha,'pre_frozen_truth_sha256':truth_sha,
            'model_entry_sha256':model_sha,'worker':'native720_stage_track_v1_frozen','hardware':platform.processor() or platform.machine(),
            'setup_ms':setup_ms,'prediction_loop_ms':total,'unsmoothed_independent_per_sample':True,'rows':preds}
    write(out,report);return report



def throughput(sample_dir,sample_sha,model_sha,out):
    """Speed-only dense sampling; no score denominator or field values exported."""
    need(sha_file(WORKER)==model_sha,'frozen stage-track entrypoint pin differs')
    q,ims=frozen_samples(sample_dir,sample_sha)
    need(all(im.size==(1280,720) for im in ims),'frozen native720 model not supported for this decoded resolution')
    sys.path.insert(0,str(WORKER.parent))
    t=time.perf_counter_ns()
    import native720_stage_track_v1_frozen as model
    worker=model.configure();setup_ms=(time.perf_counter_ns()-t)/1e6
    times=[];clock=time.perf_counter_ns()
    for im in ims:
        t=time.perf_counter_ns();r=worker(im);times.append((time.perf_counter_ns()-t)/1e6)
        need(r.get('status') in ('research_candidate_only','unsupported_viewport') and set(r['fields'])==set(FIELDS),'unexpected predictor scope')
    total=(time.perf_counter_ns()-clock)/1e6
    def quant(a,v):return sorted(a)[max(0,math.ceil(len(a)*v)-1)] if a else None
    r={'schema':'tftleopard-short-video-throughput-only/1','scope':q['scope'],'source_sha256':q['source_sha256'],
       'sample_sha256':sample_sha,'model_entry_sha256':model_sha,'sampling_cadence_ms':q['requested_cadence_ms'],
       'first_sample_pts_seconds':q['first_sample_pts_seconds'],'last_sample_pts_seconds':q['frames'][-1]['pts_seconds'],
       'requested_duration_seconds':q['requested_duration_seconds'],'sampled_frames':len(ims),
       'frame_sampling_and_png_export_ms':q['frame_sampling_and_png_export_wall_ms'],'model_configure_ms':setup_ms,
       'prediction_loop_ms':total,'first_prediction_ms':times[0],'warm_decoded_prediction_p50_ms':quant(times[1:],.5),
       'warm_decoded_prediction_p95_ms':quant(times[1:],.95),'prediction_loop_throughput_frames_per_second':len(ims)*1000/total,
       'sample_decode_plus_configure_plus_prediction_ms':q['frame_sampling_and_png_export_wall_ms']+setup_ms+total,
       'accuracy_measured':False,'field_values_exported':False,'full_source_frame_rate_processing_claimed':False}
    write(out,r);return r


def score(sample_dir,sample_sha,truth,truth_sha,predictions,pred_sha):
    q,ims=frozen_samples(sample_dir,sample_sha)
    g=read(truth,truth_sha);p=read(predictions,pred_sha)
    need(g['schema']=='tftleopard-short-video-blind-visual-review/1' and g['sample_sha256']==sample_sha and g['frozen_before_predictions'] is True and g['scope']==q['scope'],'truth not bound to pre-frozen sample')
    need(p['sample_sha256']==sample_sha and p['pre_frozen_truth_sha256']==truth_sha and p['unsmoothed_independent_per_sample'] is True,'prediction scope/label pin mismatch')
    need(len(q['frames'])==len(g['rows'])==len(p['rows']),'sample/label/pred completeness mismatch')
    cats=('readable','correct','wrong','abstain_readable','hidden','hidden_emitted','hidden_withheld','unknown','unknown_emitted','unknown_withheld')
    counts={f:{k:0 for k in cats} for f in FIELDS};weighted={f:{k:Fraction(0) for k in cats} for f in FIELDS};all_readable_correct=0;all_evaluated_readable=0
    for row,im,t,r in zip(q['frames'],ims,g['rows'],p['rows']):
        need(all(row[k]==t[k]==r[k] for k in ('file','png_sha256','pts','time_base')),'stale per-frame truth/prediction locator')
        need(set(t['fields'])==set(r['fields'])==set(FIELDS),'missing field')
        weight=Fraction(*row['sample_weight_seconds']) if row['sample_weight_seconds'] else None
        ok=True;any_visible=False
        for f in FIELDS:
            label=t['fields'][f];s=label['status'];vv=label['value'];v=r['fields'][f]['value']
            need(s in ('readable','hidden','unknown') and ((vv is not None)==(s=='readable')),'invalid review field epistemic status')
            box=label.get('roi_xyxy_px')
            if s=='readable':
                need(type(box) is list and len(box)==4 and all(type(z) is int for z in box) and 0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height
                     and label['roi_rgb_sha256']==sha(im.crop(box).tobytes()),'stale readable ROI digest')
            if s=='readable':
                any_visible=True;k='abstain_readable' if v is None else 'correct' if type(v)==type(vv) and vv==v else 'wrong'
                if k!='correct':ok=False
            else:k=s+'_emitted' if v is not None else s+'_withheld'
            for k2 in (s,k):
                counts[f][k2]+=1
                if weight is not None:weighted[f][k2]+=weight
        if any_visible:all_evaluated_readable+=1;all_readable_correct+=ok
    def rate(c):return float(c['correct']/c['readable']) if c['readable'] else None
    times=[r['latency_ms'] for r in p['rows']]
    def quant(a,v):return sorted(a)[max(0,math.ceil(len(a)*v)-1)] if a else None
    return {'schema':'tftleopard-short-video-diagnostic-aggregate/1','scope':q['scope'],'source_sha256':q['source_sha256'],'sample_sha256':sample_sha,
            'truth_sha256':truth_sha,'predictions_sha256':pred_sha,'model_entry_sha256':p['model_entry_sha256'],
            'source_probe':q['actual_stream_probe'],'requested_duration_seconds':q['requested_duration_seconds'],'requested_cadence_ms':q['requested_cadence_ms'],'requested_start_seconds':q.get('requested_start_seconds',0),
            'sampled_frames':len(q['frames']),'actual_pts_samples':[row['pts_seconds'] for row in q['frames']],
            'sampled_field_counts':counts,'sampled_field_end_to_end_readable_accuracy':{f:rate(d) for f,d in counts.items()},
            'sample_window_weighted_counts_seconds':{f:{k:float(v) for k,v in d.items()} for f,d in weighted.items()},
            'sample_window_weighted_accuracy':{f:rate(d) for f,d in weighted.items()},
            'sample_weight_interpretation':'each sample is weighted by time to next selected PTS, clipped to requested window; not continuous field truth',
            'frames_with_any_readable':all_evaluated_readable,'frames_all_readable_correct':all_readable_correct,
            'frame_sampling_and_png_export_ms':q['frame_sampling_and_png_export_wall_ms'],'model_configure_ms':p['setup_ms'],
            'prediction_loop_ms':p['prediction_loop_ms'],'first_prediction_ms':times[0],
            'warm_decoded_prediction_p50_ms':quant(times[1:],.5),'warm_decoded_prediction_p95_ms':quant(times[1:],.95),'whole_predicted_frame_p95_ms':quant(times,.95),
            'full_loop_throughput_frames_per_second':len(times)*1000/p['prediction_loop_ms'],
            'sample_decode_plus_configure_plus_prediction_ms':q['frame_sampling_and_png_export_wall_ms']+p['setup_ms']+p['prediction_loop_ms'],
            'no_frame_independence_or_qualification_claimed':True,'gameplay_event_or_training_label_produced':False}


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='op',required=True)
    prep=sub.add_parser('prepare')
    for k in ('video','source-manifest','out'):prep.add_argument('--'+k,type=Path,required=True)
    for k in ('source-sha','source-manifest-sha'):prep.add_argument('--'+k,required=True)
    prep.add_argument('--duration',type=int,default=12);prep.add_argument('--cadence-ms',type=int,default=1000);prep.add_argument('--start-seconds',type=int,default=0)
    pred=sub.add_parser('predict')
    pred.add_argument('--sample-dir',type=Path,required=True);pred.add_argument('--out',type=Path,required=True)
    for k in ('sample-sha','model-sha','truth-sha'):pred.add_argument('--'+k,required=True)
    speed=sub.add_parser('throughput');speed.add_argument('--sample-dir',type=Path,required=True);speed.add_argument('--out',type=Path,required=True)
    for k in ('sample-sha','model-sha'):speed.add_argument('--'+k,required=True)
    sc=sub.add_parser('score')
    for k in ('sample-dir','truth','predictions'):sc.add_argument('--'+k,type=Path,required=True)
    for k in ('sample-sha','truth-sha','pred-sha'):sc.add_argument('--'+k,required=True)
    args=vars(a.parse_args());op=args.pop('op')
    if op=='prepare':print(json.dumps(prepare(**args),indent=2))
    elif op=='predict':print(json.dumps(predict(**args),indent=2))
    elif op=='throughput':print(json.dumps(throughput(**args),indent=2))
    else:print(json.dumps(score(**args),indent=2))
