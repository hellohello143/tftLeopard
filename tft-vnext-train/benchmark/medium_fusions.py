"""Post-hoc historic only medium model combinations. Tiny and medium PP share family;
agreement is not statistical independence. No real labels are read here.
"""
import argparse
from common import *
def generate(manifest,medium,seq,pp90,pp85,outdir):
 m=read(manifest);idx=validate_manifest(m);sha=digest(manifest)
 files={'medium':medium,'tinyseq':seq,'pp090':pp90,'pp085':pp85}
 preds={k:validate_predictions(read(f),m,sha) for k,f in files.items()}
 plans=[]
 for other in ['tinyseq','pp090','pp085']:
  for mode in ['union','agreement']:
   plans.append(([ 'medium',other],mode))
 for other in ['pp090','pp085']:
  for mode in ['union','agreement','anchor_veto']:
   plans.append((['medium','tinyseq',other],mode))
 for keys,mode in plans:
  name='-'.join(keys+[mode]);rows=[]
  for k in idx:
   rs=[preds[t][k] for t in keys];v=[r['value'] for r in rs];known=[a for a in v if a is not None];unique=set(known)
   if len(unique)>1:value=None;reason='conflict_veto'
   elif not unique:value=None;reason='all_abstained'
   elif mode=='union':value=known[0];reason='nonconflicting_union'
   elif mode=='agreement' and len(known)>=2:value=known[0];reason='two_matching_candidates'
   elif mode=='anchor_veto' and (v[0] is not None or len(known)>=2):value=known[0];reason='medium_anchor_or_two_others_agree'
   else:value=None;reason='not_enough_agreement'
   r={field:rs[0][field] for field in ['row_id','field','source_sha256','roi_rgb_sha256']};r.update(value=value,score=None,reason=reason,elapsed_ms=sum(q['elapsed_ms'] for q in rs) if all(q['elapsed_ms'] is not None for q in rs) else None);rows.append(r)
  p={'schema':SCHEMA,'manifest_sha256':sha,'name':name,'artifacts':{files[key].name:digest(files[key]) for key in keys},'policy':'exploratory_dev_anchored','records':rows}
  validate_predictions(p,m,sha);dump(outdir/(name+'.json'),p)
if __name__=='__main__':
 here=Path(__file__).resolve().parent;ap=argparse.ArgumentParser()
 ap.add_argument('--manifest',type=Path,default=here/'manifest.json');ap.add_argument('--medium',type=Path,default=here/'ppocr-medium-050.json');ap.add_argument('--seq',type=Path,default=here/'sequence-tiny.json');ap.add_argument('--pp90',type=Path,default=here/'ppocr-090.json');ap.add_argument('--pp85',type=Path,default=here/'ppocr-085.json');ap.add_argument('--outdir',type=Path,default=here/'medium-routing')
 a=ap.parse_args();a.outdir.mkdir(exist_ok=True);generate(a.manifest,a.medium,a.seq,a.pp90,a.pp85,a.outdir)
