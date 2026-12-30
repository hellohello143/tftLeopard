from pathlib import Path
from collections import Counter
import hashlib,json,time
import numpy as np
from item_synthetic import draw_scene
from item_localize import STATES,predict_many,iou
from weights import load
P=Path(__file__).resolve().parent
def summarize(rows,method):
 cm={x:{k:0 for k in STATES} for x in STATES};loc=joint=visible=0
 owner_evidenced=owner_ok=ambiguous=ambiguous_assign=0
 for frame in rows:
  for hint,p in zip(frame['truth_hints'],frame[method]):
   actual=hint['truth_state'];pred=p['proposed_state'];cm[actual][pred]+=1
   if actual!='unknown':
    visible+=1;good=iou(hint['truth_xyxy'],p['candidate_bbox_xyxy'])>=.5
    loc+=bool(good);joint+=bool(good and actual==pred)
   if hint['owner_relation_evidenced'] and hint['truth_owner_candidate'] is not None:
    owner_evidenced+=1;owner_ok+=p['owner_candidate_id']==hint['truth_owner_candidate']
   elif hint['owner_candidate_ids']:
    ambiguous+=1;ambiguous_assign+=p['owner_candidate_id'] is not None
 per={}
 for s in STATES:
  tp=cm[s][s];fp=sum(cm[o][s] for o in STATES if o!=s);fn=sum(cm[s][o] for o in STATES if o!=s)
  per[s]={'tp':tp,'fp':fp,'fn':fn,'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None,'f1':2*tp/max(1,2*tp+fp+fn)}
 total=sum(sum(r.values()) for r in cm.values())
 return dict(total_slots=total,confusion_matrix=cm,accuracy=sum(cm[s][s] for s in STATES)/total,macro_f1=sum(x['f1'] for x in per.values())/3,per_state=per,
  visible_slots=visible,visible_localization_iou50_hits=loc,visible_localization_iou50_recall=loc/visible,visible_joint_state_and_iou50_hits=joint,visible_joint_state_and_iou50_recall=joint/visible,
  occupied_mistaken_empty=cm['occupied']['empty'],unknown_mistaken_empty=cm['unknown']['empty'],unknown_mistaken_occupied=cm['unknown']['occupied'],
  owner_evidenced_hints=owner_evidenced,owner_candidate_correct=owner_ok,ambiguous_owner_hints=ambiguous,ambiguous_owner_assignments=ambiguous_assign,
  latency_ms_p50=float(np.median([r['runtime_ms'][method] for r in rows])),latency_ms_p95=float(np.percentile([r['runtime_ms'][method] for r in rows],95)))
def main():
 model,cut=load(P/'items_weights.npz')
 report={'benchmark_scope':'synthetic generated geometry hints only; not automatic full-frame item localization or real item accuracy','threshold':cut,'weight_sha256':hashlib.sha256((P/'items_weights.npz').read_bytes()).hexdigest(),'scenes':{}}
 allrows=[]
 for name,seed,profile in [('synthetic_iid',1200000,'train'),('synthetic_shift',1300000,'challenge')]:
  rows=[]
  for i in range(100):
   img,hints=draw_scene(seed+i,profile);outs={};runtimes={}
   for method,baseline in [('heuristic',True),('learned',False)]:
    t=time.perf_counter();outs[method]=predict_many(img,hints,model,cut,baseline);runtimes[method]=(time.perf_counter()-t)*1000
   for method in outs:
    assert len(outs[method])==len(hints)
    assert all(x['catalog_id'] is None and x['holder_unit_id'] is None and x['slot_state']=='unknown' and x['occupancy_complete'] is False for x in outs[method])
   rows.append(dict(split=name,seed=seed+i,dimensions=img.shape[:2][::-1],truth_hints=hints,runtime_ms=runtimes,**outs))
  report['scenes'][name]={'frames':len(rows),**{k:summarize(rows,k) for k in ('heuristic','learned')}}
  allrows.extend(rows);print(name,json.dumps(report['scenes'][name]),flush=True)
 (P/'benchmark.json').write_text(json.dumps(report,indent=2)+'\n')
 (P/'synthetic_per_frame.jsonl').write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in allrows))
if __name__=='__main__':main()
