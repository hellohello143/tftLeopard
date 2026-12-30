"""Predeclared candidate routing experiments (no labels read; no production promotion).
Two learned model votes for new facts, or legacy development anchor with contradiction veto.
Also reports lenient non-conflicting union as a sensitivity comparator, not a deployment rule.
"""
import argparse
from common import *
def route(manifest,anchor,learned_a,learned_b,outname,mode):
 m=read(manifest);idx=validate_manifest(m);sha=digest(manifest)
 paths=[anchor,learned_a,learned_b];raw=[read(p) for p in paths]
 if len(set(digest(p) for p in paths))!=3 or any(r['policy']!='blind_roi_only' for r in raw):raise ValueError('distinct same-ROI blind artifacts required')
 p=[validate_predictions(r,m,sha) for r in raw];rows=[]
 for k in idx:
  a,b,c=[q[k] for q in p];v=[r['value'] for r in (a,b,c)]
  known=set(x for x in v if x is not None)
  if len(known)>1:chosen=None;reason='conflicting_candidates'
  elif not known:chosen=None;reason='all_abstained'
  elif mode=='anchor_veto':
   if v[0] is not None:chosen=v[0];reason='dev_anchor_no_contradiction'
   elif v[1] is not None and v[1]==v[2]:chosen=v[1];reason='two_learned_models_agree'
   else:chosen=None;reason='unconfirmed_single_learned_candidate'
  elif mode=='lenient_union':chosen=next(iter(known));reason='nonconflicting_union_sensitivity_only'
  else:raise ValueError('mode')
  rr={field:a[field] for field in ('row_id','field','source_sha256','roi_rgb_sha256')};rr.update(value=chosen,score=None,reason=reason,elapsed_ms=sum(r['elapsed_ms'] or 0 for r in (a,b,c)) if all(r['elapsed_ms'] is not None for r in (a,b,c)) else None);rows.append(rr)
 res={'schema':SCHEMA,'manifest_sha256':sha,'name':outname,'artifacts':{f.name:digest(f) for f in paths},'policy':'exploratory_dev_anchored','records':rows}
 validate_predictions(res,m,sha);return res
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,default=Path(__file__).resolve().parent/'manifest.json');ap.add_argument('--anchor',type=Path,required=True);ap.add_argument('--learned',type=Path,nargs=2,required=True);ap.add_argument('--mode',choices=['anchor_veto','lenient_union'],required=True);ap.add_argument('--out',type=Path,required=True)
 a=ap.parse_args();dump(a.out,route(a.manifest,a.anchor,*a.learned,a.mode,a.mode))
