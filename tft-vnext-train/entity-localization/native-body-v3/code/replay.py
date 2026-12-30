"""Private diagnostic candidate replay. Never trains/updates model, never reads source labels in prediction."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,collections,hashlib,json,math,sys,time,statistics
from pathlib import Path
from PIL import Image
import numpy as np
import joblib
from scipy.optimize import linear_sum_assignment
from model import predict_array,ious
P=Path(__file__).resolve().parent;ROOT=P.parent;SOURCE=ROOT.parents[1]/'modern-global-acquisition/private'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def exact_counts(pb,gt):
 a=ious(np.asarray(pb,np.int32).reshape(-1,4),np.asarray(gt,np.int32).reshape(-1,4))
 if not len(pb) or not len(gt):return 0, [0.]*len(gt)
 i,j=linear_sum_assignment((a>=.5)*(max(len(pb),len(gt))+1+a),maximize=True)
 return int((a[i,j]>=.5).sum()),a.max(0).tolist()
def predict(inputs,freeze,out,repeat):
 f=read(freeze)
 for name,digest in f['checksums'].items():assert sha(ROOT/name)==digest
 a=joblib.load(ROOT/'private/body-objectness.joblib');r=[]
 for q in read(inputs)['rows']:
  im_path=SOURCE/q['source_file'];assert sha(im_path)==q['source_sha256'];im=Image.open(im_path).convert('RGB');assert list(im.size)==q['source_dimensions']
  if im.size!=(1280,720):
   r.append(dict(source_sha256=q['source_sha256'],cohort=q['cohort'],source_dimensions=list(im.size),status='unsupported_size',candidates=[],timing_ms=[]));continue
  # No automatic production profile: direct immutable research candidate calls only.
  z=np.asarray(im,dtype=np.uint8);baseline=predict_array(z,a);t=[]
  for _ in range(repeat):
   s=time.perf_counter_ns();result=predict_array(z,a);t.append((time.perf_counter_ns()-s)/1e6);assert result==baseline
  assert all(d['identity'] is None and d['occupancy']=='unknown' and d['evidence_status']=='unreviewed_candidate' for d in baseline)
  r.append(dict(source_sha256=q['source_sha256'],cohort=q['cohort'],source_dimensions=list(im.size),status='diagnostic_candidate_only',candidates=baseline,timing_ms=t))
 for name,digest in f['checksums'].items():assert sha(ROOT/name)==digest
 out.write_text(json.dumps(dict(scope='private actual geometry diagnostic, no model updates, no approved game state, no identity',freeze_sha256=sha(freeze),inputs_sha256=sha(inputs),repeat=repeat,rows=r),indent=2,allow_nan=False)+'\n')
def score(pred,truth,out,aggregate):
 p=read(pred);refs={q['source_sha256']:q for q in read(truth)['rows']};assert len(refs)==len(p['rows']);rows=[];sums=collections.defaultdict(lambda:dict(source_count=0,refs=0,proposals=0,match=0,miss=0,unmatched=0,unsupported=0,times=[],best=[]))
 for q in p['rows']:
  g=refs[q['source_sha256']];gt=g['boxes'];pb=[z['source_body_xyxy'] for z in q['candidates']];m,best=exact_counts(pb,gt);rows.append(dict(source_sha256=q['source_sha256'],match=m,refs=len(gt),proposals=len(pb),best_iou_per_reference=best))
  for k in set((q['cohort'],'all')):
   d=sums[k];d['source_count']+=1;d['refs']+=len(gt);d['proposals']+=len(pb);d['match']+=m;d['miss']+=len(gt)-m;d['unmatched']+=len(pb)-m;d['unsupported']+=q['status']=='unsupported_size';d['times']+=q['timing_ms'];d['best']+=best
 table={}
 for k,d in sums.items():
  times=sorted(d.pop('times'));best=d.pop('best');pre=d['match']/max(1,d['proposals']);rec=d['match']/max(1,d['refs'])
  table[k]=dict(**d,label_relative_precision=pre,label_relative_recall=rec,label_relative_f1=2*pre*rec/max(1e-12,pre+rec),mean_best_iou=float(np.mean(best)) if best else None,warm_timing={'calls':len(times),'p50_ms':statistics.median(times),'p95_ms':times[math.ceil(.95*len(times))-1]} if times else None)
 out.write_text(json.dumps(dict(scope='private geometry-only score',rows=rows),indent=2)+'\n')
 aggregate.write_text(json.dumps(dict(scope='Body-localization diagnostic only. Incomplete coarse reference; unmatched proposals are not necessarily false positives. No identity claims or authorization for deployment/training on real imagery.',table=table),indent=2,allow_nan=False)+'\n');print(json.dumps(table,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='mode',required=True);a=s.add_parser('predict')
 for k in ('inputs','freeze','out'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--repeat',type=int,default=3);a=s.add_parser('score')
 for k in ('pred','truth','out','aggregate'):a.add_argument('--'+k,type=Path,required=True)
 x=p.parse_args()
 if x.mode=='predict':predict(x.inputs,x.freeze,x.out,x.repeat)
 else:score(x.pred,x.truth,x.out,x.aggregate)
