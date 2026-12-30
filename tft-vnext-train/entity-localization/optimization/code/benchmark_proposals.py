"""Independent warm CPU comparison, parity and reference-relative metrics.
Historical inputs are existing private diagnostics; never save pixels or source-level public rows.
"""
import argparse,hashlib,json,sys,time,statistics,math
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;V2=HERE.parents[1]/'v2';W=HERE.parents[3]
sys.path.insert(0,str(V2))
import localize
from weights import load
from predict_frame import run_mode
from synthetic import draw_scene
from domain import draw_domain
import optimized_proposals_v2 as fast
TOL=5e-5
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_lines(p):return [json.loads(l) for l in Path(p).open() if l.strip()]
def stats(v):
 v=sorted(v);return dict(n=len(v),p50_ms=statistics.median(v),p95_nearest_rank_ms=v[math.ceil(.95*len(v))-1],max_ms=max(v))
def metric(out,gt,th):
 return localize.match([r['estimated_body_xyxy'] for r in out],gt,th)
def f1_score(tp,fp,fn):return 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
def frame_set(include_private):
 # Generated seeds not claimed independent validation, only speed and semantic parity workload.
 for s in range(981015,981025):
  rgb,u=draw_scene(s,'challenge');yield 'generated_challenge',f'generated-{s}',rgb,[x['body_xyxy'] for x in u]
 for s in range(981050,981060):
  rgb,u=draw_domain(s);yield 'generated_domain',f'generated-{s}',rgb,[x['body_xyxy'] for x in u]
 if include_private:
  for source,path,cohort in [(V2/'per_frame.jsonl',W/'tft-cloud-test/private','historical_old12'),(W/'tft-vnext-train/fresh-reference/v2_per_frame.jsonl',W/'tft-vnext-train/fresh-reference/private','historical_fresh12')]:
   for r in load_lines(source):
    if 'local_name' not in r:continue
    file=path/r['local_name'];assert digest(file)==r['sha256']
    with Image.open(file) as im:rgb=np.asarray(im.convert('RGB'))
    yield cohort,r['sha256'],rgb,r['gt_body_xyxy']
def main():
 p=argparse.ArgumentParser();p.add_argument('--implementation',choices=['optimized_proposals_v2'],default='optimized_proposals_v2');p.add_argument('--include-private',action='store_true');p.add_argument('--repeat',type=int,default=3);p.add_argument('--out',required=True,type=Path);p.add_argument('--private-detail',type=Path);a=p.parse_args()
 global fast
 import importlib
 fast=importlib.import_module(a.implementation)
 if not 2<=a.repeat<=8:raise ValueError('repeat 2..8')
 if a.include_private and a.private_detail is None:raise ValueError('private detail required')
 wp=V2/'weights.npz';m,cut=load(wp);details=[]
 # Warm implementations once on generated scene.
 rgb,_=draw_scene(981000,'challenge');run_mode(rgb,m,cut,'learned-marker-heuristic-body');fast.detect_hybrid(rgb,m,cut)
 for cohort,key,rgb,gt in frame_set(a.include_private):
  f0,b0=localize.get_candidates(rgb);f1,b1=fast.get_candidates(rgb)
  assert f0.shape==f1.shape and b0==b1
  ferr=float(np.max(np.abs(f0-f1))) if f0.size else 0.; feature_parity=bool(np.allclose(f0,f1,rtol=0,atol=TOL))
  if not feature_parity:raise ValueError('feature tolerance exceeded '+cohort)
  if len(f0):
   s0=m['classifier'].predict_proba(f0)[:,1];s1=m['classifier'].predict_proba(f1)[:,1];score_delta=float(np.max(np.abs(s0-s1)))
   assert np.array_equal(fast.predict_forest_vectorized(m['classifier'],f1),m['classifier'].predict_proba(f1)), 'vectorized forest changed output'

  else:score_delta=0.
  old=run_mode(rgb,m,cut,'learned-marker-heuristic-body');new=fast.detect_hybrid(rgb,m,cut)
  if old!=new:raise ValueError('candidate output mismatch '+cohort)
  timings={k:[] for k in ['baseline_total','optimized_total','baseline_proposals','optimized_proposals']}
  calls={'baseline_total':lambda:run_mode(rgb,m,cut,'learned-marker-heuristic-body'),'optimized_total':lambda:fast.detect_hybrid(rgb,m,cut),'baseline_proposals':lambda:localize.get_candidates(rgb),'optimized_proposals':lambda:fast.get_candidates(rgb)}
  for i in range(a.repeat):
   order=list(calls) if i%2==0 else list(reversed(calls))
   for name in order:
    t=time.perf_counter_ns();calls[name]();timings[name].append((time.perf_counter_ns()-t)/1e6)
  details.append(dict(cohort=cohort,frame_key=key,proposal_count=len(b0),candidate_count=len(old),reference_count=len(gt),features_abs_max_delta=ferr,features_within_tolerance=feature_parity,marker_score_max_delta=score_delta,output_exact=True,timings_ms=timings,reference_metrics={str(th):{'old':metric(old,gt,th),'optimized':metric(new,gt,th)} for th in (.25,.5,.75)}))
  if a.private_detail:a.private_detail.write_text(json.dumps(details,indent=2)+'\n')
  if len(details)%10==0:print('parity/timing frames complete',len(details),cohort,flush=True)
 def group(rows):
  timing={k:stats([t for r in rows for t in r['timings_ms'][k]]) for k in rows[0]['timings_ms']}
  metrics={}
  for th in ('.25','.5','.75'):
   label=str(float(th));metrics[label]={}
   for variant in ('old','optimized'):
    c=np.sum([r['reference_metrics'][label][variant] for r in rows],axis=0).tolist();metrics[label][variant]=dict(tp=c[0],fp=c[1],fn=c[2],f1=f1_score(*c))
  return dict(frames=len(rows),total_candidates=sum(r['candidate_count'] for r in rows),total_proposals=sum(r['proposal_count'] for r in rows),total_reference_boxes=sum(r['reference_count'] for r in rows),exact_outputs=sum(r['output_exact'] for r in rows),maximum_feature_abs_delta=max(r['features_abs_max_delta'] for r in rows),maximum_classifier_score_delta=max(r['marker_score_max_delta'] for r in rows),timing=timing,p50_total_speedup=timing['baseline_total']['p50_ms']/timing['optimized_total']['p50_ms'],p95_total_speedup=timing['baseline_total']['p95_nearest_rank_ms']/timing['optimized_total']['p95_nearest_rank_ms'],reference_metrics=metrics)
 groups={co:group([r for r in details if r['cohort']==co]) for co in sorted({r['cohort'] for r in details})}
 report=dict(scope='Same frozen v2 synthetic marker model; generated scenes and existing private historical diagnostics. Candidate outputs exact in tested scenes; float32 feature tolerance 5e-5. Reference-relative body boxes, no identity/current-patch/full video claims; warm decoded RGB CPU, no I/O/model startup. New code opt-in only.',implementation=a.implementation,weights_sha256=digest(wp),baseline_code_sha256=digest(V2/'localize.py'),optimized_code_sha256=digest(Path(fast.__file__)),repeats=a.repeat,groups=groups,all_test_frames=len(details),all_proposal_and_candidate_outputs_exact=True,feature_tolerance_abs=TOL,private_pixels_exported=False)
 a.out.write_text(json.dumps(report,indent=2)+'\n')
 if a.private_detail:a.private_detail.write_text(json.dumps(details,indent=2)+'\n')
 print(json.dumps({k:{'frames':v['frames'],'speedup':v['p50_total_speedup'],'old_median':v['timing']['baseline_total']['p50_ms'],'optimized_median':v['timing']['optimized_total']['p50_ms'],'delta':v['maximum_feature_abs_delta']} for k,v in groups.items()},indent=2))
if __name__=='__main__':main()
