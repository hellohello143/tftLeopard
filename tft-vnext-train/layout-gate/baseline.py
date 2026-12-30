"""Fixed-coordinate baseline from synthetic training annotations only; no fitted real data."""
import json
from pathlib import Path
import numpy as np
from render import FIELDS
from train import iou
P=Path(__file__).resolve().parent
def summarize(rows,fld):
 rows=[r for r in rows if r['field']==fld]
 good=[r for r in rows if (r.get('true_xyxy') is not None or r.get('manual_readable_target'))]
 scored=[]
 for r in good:
  truth=r.get('true_xyxy',r.get('manual_roi_xyxy'))
  scored.append((iou(B[fld],truth),iou(r['diagnostic_xyxy'],truth) if 'diagnostic_xyxy' in r else r['proposal_iou']))
 return {'n_visible':len(good),'candidate_all_true_positive':len(good),'candidate_all_hidden_false_positive':len(rows)-len(good),'median_train_roi':B[fld],'fixed_mean_iou':float(np.mean([s[0] for s in scored])) if scored else None,'fixed_iou_ge_0_5':sum(s[0]>=.5 for s in scored),'learned_mean_iou':float(np.mean([s[1] for s in scored])) if scored else None,'learned_iou_ge_0_5':sum(s[1]>=.5 for s in scored)}
if __name__=='__main__':
 train=[r for r in map(json.loads,(P/'samples.jsonl').read_text().splitlines()) if r['split']=='train']
 B={f:np.median([r['boxes_xyxy'][f] for r in train if r['boxes_xyxy'][f] is not None],axis=0).tolist() for f in FIELDS}
 syn=[json.loads(l) for l in (P/'synthetic-frame-results.jsonl').read_text().splitlines()]
 hist=json.loads((P/'historical-results.json').read_text())['targets']
 result={'status':'fixed training-median geometry baseline, all-visible classification baseline','synthetic':{f:summarize(syn,f) for f in FIELDS},'historical':{f:summarize(hist,f) for f in ['round','level','gold']}}
 (P/'baseline-results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
 print(json.dumps(result,indent=2))
