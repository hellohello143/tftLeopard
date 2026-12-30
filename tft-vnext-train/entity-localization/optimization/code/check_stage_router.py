"""Independent private end-to-end audit of frozen stage+scene+ROI+OCR runner.
Native unsupported paths measured separately and never represented as successful inference.
"""
import argparse,sys,time,json,hashlib,statistics,math
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;W=HERE.parents[3];P=W/'tft-public-footage/stage-visibility'
sys.path.insert(0,str(P))
from extra_eval import load_gate
from evaluate import prior_models,predict_frame,NATIVE_PROFILE
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def summary(times):
 x=sorted(times);return dict(n=len(x),median_ms=statistics.median(x),p95_nearest_rank_ms=x[math.ceil(len(x)*.95)-1],max_ms=x[-1])
def signature(r):return r.get('scene'),r.get('status'),{f:(p['eligible'],p['candidate_roi'],p['ocr']['value']) for f,p in r.get('fields',{}).items()}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--repeat',type=int,default=8);a=ap.parse_args()
 if not 2<=a.repeat<=20:raise ValueError('repeat 2..20')
 g=load_gate();loc,scene=prior_models();base=W/'tft-public-footage';rf=base/'rf100-real-training';fresh=base/'identity-expansion';native=W/'tft-vnext-train/visual-acquisition'
 groups=[('historical_locked7',rf/'private',[dict(local_name=r['local_name'],source_sha256=r['image_sha256_from_lfs']) for r in read(rf/'manifest.json') if r['split']=='test'],None,P/'private/test-label-free.json',rf/'test-labels.json'),('historical_fresh_exact2',fresh/'private',[dict(local_name=r['local_name'],source_sha256=r['image_sha256_from_lfs']) for r in read(fresh/'manifest.json') if r['split']=='fresh_exact_real_eval'],None,P/'private/fresh-label-free.json',fresh/'experiment/private/fresh-core-truth.json'),('native_unsupported3',native/'private',[dict(local_name=r['local_name'],source_sha256=r['sha256']) for r in read(native/'copilot-example-manifest.json')],NATIVE_PROFILE['name'],P/'private/native-label-free.json',None)]
 out={}
 # Model inference receives source pixel frame only, no annotations/profile labels.
 for name,root,source,profile,frozen,truth in groups:
  prior={r['source_sha256']:r for r in read(frozen)};pred={};frames=[];exact=0;times=[];attempts=[]
  for r in source:
   p=root/r['local_name'];assert sha(p)==r['source_sha256']
   with Image.open(p) as im:frame=im.convert('RGB')
   frames.append((r['source_sha256'],frame))
   candidate=predict_frame(g,loc,scene,frame,profile=profile);assert candidate['game_state'] is None
   assert signature(candidate)==signature(prior[r['source_sha256']]);exact+=1;pred[r['source_sha256']]=candidate
  for i in range(a.repeat):
   for h,frame in frames:
    t=time.perf_counter_ns();r=predict_frame(g,loc,scene,frame,profile=profile);times.append((time.perf_counter_ns()-t)/1e6)
    assert signature(r)==signature(pred[h]);attempts.append(sum(x['eligible'] for x in r.get('fields',{}).values()))
  group=dict(frames=len(frames),frozen_prediction_sha256=sha(frozen),exact_candidate_parity=exact,timing=summary(times),attempted_fields_per_frame={str(x):attempts.count(x) for x in sorted(set(attempts))})
  if truth:
   rows=read(truth);correct=wrong=abstain=hidden=0;reference_fields=0;roi_exact=0
   for t in rows:
    h=t['source_sha256'];f=t['field'];v=t['manual_ground_truth'];p=pred[h]['fields'][f];x=p['ocr']['value']
    if v is None:hidden+=int(x is not None)
    else:reference_fields+=1;correct+=int(x==v);wrong+=int(x is not None and x!=v);abstain+=int(x is None)
    roi_exact+=int(p['candidate_roi']==t['roi_xyxy'])
   assert correct+wrong+abstain==reference_fields
   group['metrics']=dict(correct=correct,wrong=wrong,abstain=abstain,visible=reference_fields,hidden_false_accepts=hidden,roi_exact=roi_exact)
  else:
   assert all(x==0 for x in attempts)
   group['scope']='unsupported native geometry/profile recognition: all withheld, not successful full inference and no accuracy evaluation'
  out[name]=group
 result=dict(scope='independent frozen replay; decoded RGB CPU only, no entity or video decode. Historical source date families overlap and fresh two images are same-era; not new game independence.',groups=out,combined_visible=out['historical_locked7']['metrics']['visible']+out['historical_fresh_exact2']['metrics']['visible'],combined_correct=out['historical_locked7']['metrics']['correct']+out['historical_fresh_exact2']['metrics']['correct'],gate_met=False,gate_reason='combined old legacy replay 25/27 below 95%; tiny fresh sample and all native withheld; independent current-patch full inference not available',raw_media_exported=False)
 a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
