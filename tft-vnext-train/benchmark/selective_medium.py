"""Counterfactual review-routing workload from measured crop predictions only.
Fast strict synthetic tiny + PP090, invoke medium on missing/disagreement.
No threshold tuning; this is post-hoc replay, not actual measured assembled pipeline.
"""
from common import *
import argparse
def main():
 h=Path(__file__).resolve().parent;ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,default=h/'manifest.json');ap.add_argument('--strict',type=Path,default=h/'sequence-tiny-strict.json');ap.add_argument('--pp',type=Path,default=h/'ppocr-090.json');ap.add_argument('--medium',type=Path,default=h/'ppocr-medium-050.json');a=ap.parse_args()
 m=read(a.manifest);idx=validate_manifest(m);sha=digest(a.manifest);files=[a.strict,a.pp,a.medium];preds=[validate_predictions(read(p),m,sha) for p in files]
 results=[];escalations=0
 for k in idx:
  s,p,med=[x[k] for x in preds];x,y,z=[r['value'] for r in (s,p,med)]
  if x is not None and x==y:
   chosen=x;reason='fast_agreement';esc=False
  else:
   esc=True;escalations+=1
   if z is None:chosen=None;reason='medium_abstained'
   elif x is None and y is None:chosen=z;reason='medium_only'
   elif all(v in (None,z) for v in (x,y)):chosen=z;reason='medium_confirms_no_conflict'
   else:chosen=None;reason='reader_conflict'
  t=s['elapsed_ms']+p['elapsed_ms']+(med['elapsed_ms'] if esc else 0) if all(r['elapsed_ms'] is not None for r in (s,p,med)) else None
  r={f:s[f] for f in ('row_id','field','source_sha256','roi_rgb_sha256')};r.update(value=chosen,score=None,reason=reason,elapsed_ms=t);results.append(r)
 report={'schema':SCHEMA,'manifest_sha256':sha,'name':'posthoc-selective-medium-confirmation','artifacts':{f.name:digest(f) for f in files},'policy':'exploratory_dev_anchored','records':results};validate_predictions(report,m,sha);dump(h/'selective-medium.json',report)
 dump(h/'selective-medium-workload.json',dict(scope='post-hoc replay of sequential measured crop call timings; no actual assembled pipeline throughput or production selection',crops=len(results),medium_escalations=escalations,medium_skipped=len(results)-escalations,source_predictions={f.name:digest(f) for f in files}))
if __name__=='__main__':main()
