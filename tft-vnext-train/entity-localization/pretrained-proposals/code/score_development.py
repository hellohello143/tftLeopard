"""Seen-development geometry comparison; label-relative only; no model training or threshold promotion."""
import json,collections,math,statistics
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from propose import iou
P=Path(__file__).resolve().parent;ROOT=P.parent;E=ROOT.parent
old=E/'native-body-v3/private';ref={q['source_sha256']:q for q in json.loads((old/'predeclared-18-reference-normalized.json').read_text())['rows']};marker={q['source_sha256']:q for q in json.loads((old/'baseline-18-predictions.json').read_text())['rows']}
raw=json.loads((ROOT/'private/dino-18-development-predictions.json').read_text());assert set(ref)=={q['source_sha256'] for q in raw['rows']}==set(marker)
def match(b,g):
 a=iou(np.asarray(b).reshape(-1,1,4),np.asarray(g).reshape(1,-1,4))
 if not len(b) or not len(g):return 0,[0.]*len(g)
 m,n=linear_sum_assignment((a>=.5)*(max(len(b),len(g))+1+a),maximize=True)
 return int((a[m,n]>=.5).sum()),a.max(0).tolist()
def union(a,b):
 # Prior accepted as proposal only. Preserve distinct DINO candidates, remove redundant overlap.
 result=list(a)
 for q in b:
  if result and np.any(iou(np.asarray(result),np.asarray(q))>=.55):continue
  result.append(q)
 return result
stats=collections.defaultdict(lambda:dict(sources=0,refs=0,proposals=0,matched=0,best_iou=[],latency=[]))
for q in raw['rows']:
 h=q['source_sha256'];r=ref[h];b=[d['source_body_xyxy'] for d in q['candidates']];m=[d['source_body_xyxy'] for d in marker[h]['candidates']]
 arms={'prior_marker':m}
 for cap in (40,80,160):
  arms['dino_'+str(cap)]=b[:cap];arms['union_marker_dino_'+str(cap)]=union(m,b[:cap])
 for k,boxes in arms.items():
  n,best=match(boxes,r['boxes'])
  lat=q['timing_ms'][0]+(statistics.median(marker[h]['timing_ms']) if k.startswith('union') else 0) if k!='prior_marker' else statistics.median(marker[h]['timing_ms'])
  for group in ('all',r['cohort']):
   d=stats[group,k];d['sources']+=1;d['refs']+=len(r['boxes']);d['proposals']+=len(boxes);d['matched']+=n;d['best_iou']+=best;d['latency']+=[lat]
out=[]
for (group,arm),d in stats.items():
 n=d['matched'];pre=n/max(1,d['proposals']);rec=n/max(1,d['refs']);t=sorted(d.pop('latency'));best=d.pop('best_iou')
 out.append(dict(cohort=group,arm=arm,**d,label_relative_precision=pre,label_relative_recall=rec,label_relative_f1=2*pre*rec/max(1e-12,pre+rec),mean_best_iou=float(np.mean(best)),single_call_frame_latency_p50_ms=statistics.median(t),single_call_frame_latency_p95_ms=t[math.ceil(.95*len(t))-1]))
a={'scope':'Already-seen development only, unsupervised frozen pretrained patch proposals; exploratory cap/union tradeoff; no model tuning or qualified current patch/identity/production claim. Incomplete reference, unmatched not necessarily false positive. Latencies one call per image, not stable warm benchmark; union times additive estimated from separately measured stages.','results':out}
(ROOT/'public/development-aggregate.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps([x for x in out if x['cohort']=='all'],indent=2))
