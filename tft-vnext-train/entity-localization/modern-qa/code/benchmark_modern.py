"""Research-only body localization benchmark with pinned native/half-size experiment.

Two phases: predict never reads reference geometry, score does not import predictor.
Existing 640-square adapter rejects these sizes; direct calls are diagnostics only.
"""
import argparse,collections,hashlib,json,os,sys,time,math,statistics
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
H=Path(__file__).resolve().parent;ROOT=H.parent;E=ROOT.parent;BASE=E.parent/'modern-global-acquisition/private'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
stat=lambda xs:{'n':len(xs),'p50_ms':statistics.median(xs),'p95_ms':sorted(xs)[math.ceil(.95*len(xs))-1],'max_ms':max(xs)}
def verify_protocol(proto):
 for f,h in proto['pinned_implementations'].items():
  if sha(ROOT/f)!=h:raise ValueError('implementation changed: '+f)
def predict(out):
 p=ROOT/'private';pr=read(p/'protocol.json');verify_protocol(pr)
 assert sha(p/'prediction-inputs.json')==pr['prediction_inputs_sha256']
 sys.path.insert(0,str(E/'v2'));from weights import load;from predict_frame import run_mode
 sys.path.insert(0,str(E/'optimization/code'));from optimized_proposals_v2 import detect_hybrid
 from opt_in_adapter import candidate_sidecar
 model,cutoff=load(E/'v2/weights.npz')
 arms={'v2_fixed_heuristic':lambda x:run_mode(x,model,cutoff,'heuristic'),'v2_learned_marker_heuristic_body_original':lambda x:run_mode(x,model,cutoff,'learned-marker-heuristic-body'),'v2_learned_marker_heuristic_body_optimized':lambda x:detect_hybrid(x,model,cutoff)}
 result=[];refusals={}
 for r in read(p/'prediction-inputs.json')['rows']:
  f=BASE/r['source_file'];assert sha(f)==r['source_sha256'];im=Image.open(f).convert('RGB');assert list(im.size)==r['source_dimensions']
  for geometry,dims in pr['geometries'].items():
   def convert():
    q=im if list(im.size)==dims else im.resize(tuple(dims),Image.Resampling.LANCZOS)
    return np.asarray(q,dtype=np.uint8)
   # Actual deployed opt-in proof: same non-square shape is refused.
   try:
    candidate_sidecar(convert(),model,cutoff,source_sha256='a'*64,source_rgb_sha256='b'*64,model_sha256='c'*64,profile_sha256='d'*64)
   except ValueError as e:refusals[geometry]=str(e)
   else:raise AssertionError('unsupported geometry accepted')
   for arm,fn in arms.items():
    scale=1280/dims[0];sx=scale;sy=720/dims[1];assert sx==sy
    def run():
     q=fn(convert())
     for d in q:
      assert d.get('entity_kind')=='unknown' and d.get('occupancy')=='unknown' and d.get('evidence_status')=='unreviewed_candidate'
      d['source_marker_xyxy']=[x*(sx if i%2==0 else sy) for i,x in enumerate(d['marker_xyxy'])]
      d['source_body_xyxy']=[x*(sx if i%2==0 else sy) for i,x in enumerate(d['estimated_body_xyxy'])]
     return q
    baseline=run();times=[]
    for _ in range(3):
     t=time.perf_counter_ns();q=run();times.append((time.perf_counter_ns()-t)/1e6);assert q==baseline,'non-deterministic candidates'
    result.append(dict(source_sha256=r['source_sha256'],cohort=r['cohort'],geometry=geometry,arm=arm,candidates=baseline,timing_ms=times))
 verify_protocol(pr)
 out.write_text(json.dumps(dict(scope='private candidate-only, no identity/body evidence fact promotion',protocol_sha256=sha(p/'protocol.json'),source_input_sha256=sha(p/'prediction-inputs.json'),production_adapter_refusals=refusals,rows=result),indent=2,allow_nan=False)+'\n')
def iou(a,b):
 inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
 den=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter
 return inter/den if den>0 else 0.
def matching(pred,gt):
 a=np.array([[iou(x,y) for y in gt] for x in pred],float).reshape(len(pred),len(gt))
 if not len(pred) or not len(gt):return [],[0.]*len(gt)
 # Large cardinality weight ensures an extra valid pair beats any difference in IoU sum.
 weight=(a>=.5)*(max(len(pred),len(gt))+1+a)
 i,j=linear_sum_assignment(weight,maximize=True)
 matches=[(int(x),int(y),float(a[x,y])) for x,y in zip(i,j) if a[x,y]>=.5]
 return matches,a.max(0).tolist()
def score(pred,out,aggregate):
 p=ROOT/'private';pr=read(p/'protocol.json');d=read(pred);assert d['protocol_sha256']==sha(p/'protocol.json') and sha(p/'reference.json')==pr['reference_sha256']
 refs={r['source_sha256']:r for r in read(p/'reference.json')['rows']};groups={};detail=[];parities=[]
 keyed={(r['source_sha256'],r['geometry'],r['arm']):r for r in d['rows']}
 assert len(keyed)==len(refs)*len(pr['geometries'])*len(pr['arms'])==len(d['rows'])
 for r in d['rows']:
  h=r['source_sha256'];ref=refs[h];gt=ref['boxes'];pb=[q['source_body_xyxy'] for q in r['candidates']]
  match,best=matching(pb,gt);errors=[]
  for i,j,v in match:
   a=np.asarray(pb[i]);b=np.asarray(gt[j]);errors.append(dict(iou=v,delta_xyxy=(a-b).tolist(),center_delta=((a[:2]+a[2:]-b[:2]-b[2:])/2).tolist()))
  detail.append(dict(source_sha256=h,cohort=r['cohort'],geometry=r['geometry'],arm=r['arm'],n_ref=len(gt),n_proposals=len(pb),tp=len(match),unmatched_proposals=len(pb)-len(match),misses=len(gt)-len(match),best_iou_per_reference=best,matched_offset_rows=errors))
  for cohort in (r['cohort'],'all'):
   k=(cohort,r['geometry'],r['arm']);g=groups.setdefault(k,dict(source_count=0,references=0,proposals=0,matched=0,unmatched_proposals=0,misses=0,times=[],best=[],offsets=[]))
   g['source_count']+=1;g['references']+=len(gt);g['proposals']+=len(pb);g['matched']+=len(match);g['unmatched_proposals']+=len(pb)-len(match);g['misses']+=len(gt)-len(match);g['times']+=r['timing_ms'];g['best']+=best;g['offsets']+=errors
 for h in refs:
  for geometry in pr['geometries']:
   o=keyed[h,geometry,'v2_learned_marker_heuristic_body_original']['candidates'];q=keyed[h,geometry,'v2_learned_marker_heuristic_body_optimized']['candidates']
   parities.append(dict(source_sha256=h,geometry=geometry,exact=o==q,original_count=len(o),optimized_count=len(q)))
 table=[]
 for (cohort,geometry,arm),g in groups.items():
  m,n,k=g['matched'],g['proposals'],g['references'];pre=m/n if n else 0.;rec=m/k if k else 0.;times=g.pop('times');best=g.pop('best');offs=g.pop('offsets')
  table.append(dict(cohort=cohort,geometry=geometry,arm=arm,**g,label_relative_precision=pre,label_relative_recall=rec,label_relative_f1=2*pre*rec/(pre+rec) if pre+rec else 0.,best_iou_mean=float(np.mean(best)),best_iou_median=float(np.median(best)),matched_iou_mean=float(np.mean([x['iou'] for x in offs])) if offs else None,matched_center_abs_mean_px=np.mean(np.abs([x['center_delta'] for x in offs]),axis=0).tolist() if offs else None,matched_edge_abs_mean_px=np.mean(np.abs([x['delta_xyxy'] for x in offs]),axis=0).tolist() if offs else None,warm_timing=stat(times)))
 out.write_text(json.dumps(dict(prediction_sha256=sha(pred),details=detail,parity=parities),indent=2)+'\n')
 public=dict(scope='Selected static body localization diagnostic on staged pre-release and December context. Coarse second-reviewed visible labels incomplete, unmatched proposals are not necessarily actual false positives. Source patch/match independence unverified. No identities, no training, no raw media, no production promotion.',source_count=len(refs),labels=sum(len(r['boxes']) for r in refs.values()),production_adapter_refusals=d['production_adapter_refusals'],exact_candidate_parity={'matched_source_geometry_pairs':sum(x['exact'] for x in parities),'total':len(parities)},results=table)
 aggregate.write_text(json.dumps(public,indent=2,allow_nan=False)+'\n')
 print(json.dumps([r for r in table if r['cohort']=='all'],indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='mode',required=True);a=s.add_parser('predict');a.add_argument('--out',type=Path,required=True);a=s.add_parser('score');a.add_argument('--prediction',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--aggregate',type=Path,required=True);a=p.parse_args()
 if a.mode=='predict':predict(a.out)
 else:score(a.prediction,a.out,a.aggregate)
