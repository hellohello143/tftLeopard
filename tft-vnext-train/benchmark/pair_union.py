"""Exploratory union of two crop-only readers. No labels read.
This comparison is post-hoc development analysis, not deployment threshold selection.
"""
from common import *
import argparse
def union(manifest,a,b,out,name):
 m=read(manifest);idx=validate_manifest(m);sha=digest(manifest);pa,pb=read(a),read(b)
 if pa['policy']!='blind_roi_only' or pb['policy']!='blind_roi_only' or digest(a)==digest(b):raise ValueError('two different blind readers required')
 xa,xb=[validate_predictions(p,m,sha) for p in [pa,pb]];rows=[]
 for k in idx:
  x,y=xa[k],xb[k];vals=set(v for v in (x['value'],y['value']) if v is not None)
  value=next(iter(vals)) if len(vals)==1 else None
  reason='posthoc_dev_union_nonconflicting' if value is not None else 'both_abstained' if not vals else 'candidate_conflict'
  r={key:x[key] for key in ['row_id','field','source_sha256','roi_rgb_sha256']};r.update(value=value,score=None,reason=reason,elapsed_ms=x['elapsed_ms']+y['elapsed_ms'] if x['elapsed_ms'] is not None and y['elapsed_ms'] is not None else None);rows.append(r)
 outp={'schema':SCHEMA,'manifest_sha256':sha,'name':name,'artifacts':{a.name:digest(a),b.name:digest(b)},'policy':'exploratory_dev_anchored','records':rows};validate_predictions(outp,m,sha);dump(out,outp)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,default=Path(__file__).resolve().parent/'manifest.json');ap.add_argument('--inputs',type=Path,nargs=2,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--name',required=True)
 a=ap.parse_args();union(a.manifest,*a.inputs,a.out,a.name)
