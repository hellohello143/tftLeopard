"""Warm decoded-frame CPU vs wall-time profile, original and optimized entity, HUD+entity budget separately.
Private input only with --include-private; no training, media or source-row export to public report.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import argparse,sys,time,json,hashlib,math,statistics,resource
from pathlib import Path
from PIL import Image
import numpy as np
from threadpoolctl import threadpool_limits,threadpool_info
HERE=Path(__file__).resolve().parent;O=HERE.parents[1];V2=O.parent/'v2';W=HERE.parents[4]
sys.path.insert(0,str(V2));sys.path.insert(0,str(O/'code'))
import optimized_proposals_v2 as fast
import localize
from predict_frame import run_mode
from weights import load
from synthetic import draw_scene
from domain import draw_domain
P=W/'tft-public-footage/stage-visibility';sys.path.insert(0,str(P))
from extra_eval import load_gate
from evaluate import prior_models,predict_frame,NATIVE_PROFILE
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def stat(v):
 a=sorted(v);return dict(n=len(a),p50=statistics.median(a),p95_nearest_rank=a[math.ceil(.95*len(a))-1],max=a[-1])
def call(fn):
 before=resource.getrusage(resource.RUSAGE_SELF);t=time.perf_counter_ns();c=time.process_time_ns();x=fn();cpu=(time.process_time_ns()-c)/1e6;wall=(time.perf_counter_ns()-t)/1e6;after=resource.getrusage(resource.RUSAGE_SELF)
 return x,dict(wall_ms=wall,cpu_ms=cpu,wall_minus_cpu_ms=wall-cpu,voluntary_ctx=after.ru_nvcsw-before.ru_nvcsw,involuntary_ctx=after.ru_nivcsw-before.ru_nivcsw)
def load_rgb(root,row,sha_key='sha256'):
 p=root/row['local_name'];assert sha(p)==row[sha_key]
 with Image.open(p) as x:return x.convert('RGB')
def synthetic_mask_stress(size,spacing):
 w,h=size;rng=np.random.default_rng(1201);a=rng.integers(0,32,(h,w,3),dtype=np.uint8)
 # Deliberate many chromatic components + rows touching borders, for algorithmic work stress only.
 for y in range(0,h,spacing):
  for x in range(0,w,spacing):
   a[y:min(h,y+3),x:min(w,x+10)]=[14,220,72]
 return a
def group_summary(rows):
 out={}
 for stage in sorted({s for r in rows for s in r['timing']}):
  ts=[r['timing'][stage] for r in rows if stage in r['timing']]
  out[stage]={key:stat([t[key] for t in ts]) for key in ts[0]}
 return out
def main():
 p=argparse.ArgumentParser();p.add_argument('--include-private',action='store_true');p.add_argument('--out',type=Path,required=True);p.add_argument('--repeat',type=int,default=5);a=p.parse_args();assert 2<=a.repeat<=12
 m,cut=load(V2/'weights.npz');g=load_gate();loc,scene=prior_models()
 # Preload decoded frames, no video/media I/O in timing.
 cases=[]
 for seed in (981015,981016):
  r,_=draw_scene(seed,'challenge');cases.append(('generated_640',Image.fromarray(r),None))
 r,_=draw_domain(981077);cases.append(('generated_640',Image.fromarray(r),None))
 cases.append(('stress_sparse_640',Image.fromarray(synthetic_mask_stress((640,640),180)),None))
 cases.append(('stress_many_components_640',Image.fromarray(synthetic_mask_stress((640,640),38)),None))
 cases.append(('stress_generated_native',Image.fromarray(synthetic_mask_stress((1920,1080),115)),NATIVE_PROFILE['name']))
 if a.include_private:
  # Full HUD + entity budget on historical 7+2, source hash verified against source manifest.
  b=W/'tft-public-footage';rf=b/'rf100-real-training';fresh=b/'identity-expansion'
  for label,root,manifest,split in [('historical_locked7',rf/'private',rf/'manifest.json','test'),('historical_fresh2',fresh/'private',fresh/'manifest.json','fresh_exact_real_eval')]:
   for r in read(manifest):
    if r['split']==split:cases.append((label,load_rgb(root,r,'image_sha256_from_lfs'),None))
  v=W/'tft-vnext-train/visual-acquisition'
  for r in read(v/'copilot-example-manifest.json'):cases.append(('native_diagnostic3',load_rgb(v/'private',r),NATIVE_PROFILE['name']))
 results=[];checks=[]
 with threadpool_limits(limits=1):
  tp=threadpool_info()
  for cohort,img,profile in cases:
   rgb=np.asarray(img.convert('RGB'));X,boxes=localize.get_candidates(rgb);Y,b2=fast.get_candidates(rgb)
   if boxes!=b2:raise RuntimeError('proposal parity failed '+cohort)
   delta=float(np.max(np.abs(X-Y))) if X.size else 0
   if delta>5e-5:raise RuntimeError('feature tolerance '+cohort+str(delta))
   old=run_mode(rgb,m,cut,'learned-marker-heuristic-body');new=fast.detect_hybrid(rgb,m,cut)
   if old!=new:raise RuntimeError('candidate parity failed '+cohort)
   # Native/unsupported only research parity; no downstream production dispatch.
   native=img.size!=(640,640)
   checks.append(dict(cohort=cohort,dimensions=list(img.size),proposals=len(boxes),accepted_candidates=len(new),max_abs_feature_delta=delta,output_exact=True,native_test_not_runtime_qualification=native))
   # Warm both stages then repeat. Separately profile complete HUD+entity sequential budget.
   predict_frame(g,loc,scene,img,profile=profile);fast.detect_hybrid(rgb,m,cut)
   for i in range(a.repeat):
    timings={}
    hud,ht=call(lambda:predict_frame(g,loc,scene,img,profile=profile));timings['hud_candidate_pipeline']=ht
    pred,et=call(lambda:fast.detect_hybrid(rgb,m,cut));timings['entity_optimized_total']=et
    if pred!=new:raise RuntimeError('repeat parity failure')
    props,pt=call(lambda:fast.get_candidates(rgb));timings['entity_proposals']=pt
    score,ct=call(lambda:fast.predict_forest_vectorized(m['classifier'],props[0]));timings['entity_classifier']=ct
    # Actual sequential pair fresh calls, measure end-to-end decoded-frame compute.
    pair,it=call(lambda:(predict_frame(g,loc,scene,img,profile=profile),fast.detect_hybrid(rgb,m,cut)));timings['hud_plus_entity_serial']=it
    eligible=sum(bool(x['eligible']) for x in hud.get('fields',{}).values())
    assert hud.get('game_state') is None
    if native:assert eligible==0
    results.append(dict(cohort=cohort,is_native=native,hud_eligible_fields=eligible,proposal_count=len(boxes),timing=timings))
   print('completed',cohort,img.size,len(boxes),flush=True)
 out={}
 for cohort in sorted({x['cohort'] for x in results}):
  rows=[r for r in results if r['cohort']==cohort];ch=[x for x in checks if x['cohort']==cohort];out[cohort]=dict(frames=len(ch),calls=len(rows),exact_outputs=sum(x['output_exact'] for x in ch),max_feature_abs_delta=max(x['max_abs_feature_delta'] for x in ch),proposal_count_range=[min(x['proposals'] for x in ch),max(x['proposals'] for x in ch)],hud_eligible_counts={str(k):sum(r['hud_eligible_fields']==k for r in rows) for k in sorted({r['hud_eligible_fields'] for r in rows})},timing=group_summary(rows))
 # Report thread types/counts, no local paths.
 pools=[{k:r[k] for k in ('user_api','internal_api','num_threads','version') if k in r} for r in tp]
 report=dict(scope='Warmed decoded RGB compute only, no I/O/decode/storage; serial HUD+entity actually invoked. Native diagnostics have no eligible HUD fields and entity parity test is not native qualification. Shared CPU not isolated; process CPU vs wall and context switches reported.',threadpools=pools,repeat=a.repeat,model_sha256=sha(V2/'weights.npz'),optimized_sha256=sha(O/'code/optimized_proposals_v2.py'),groups=out,peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,raw_pixels_exported=False)
 a.out.write_text(json.dumps(report,indent=2)+'\n');print('done',len(cases),'cases',len(results),'pairs')
if __name__=='__main__':main()
