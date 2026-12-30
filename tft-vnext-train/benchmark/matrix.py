"""Post-hoc fixed reader routing comparisons on the known development crops.
Do not mix 0.90 and 0.85 model variants as separate votes.
No reference file loaded during generation.
"""
import argparse
from common import *
def generate(manifest,tiny,tuned,p90,p85,outdir):
 m=read(manifest);idx=validate_manifest(m);sha=digest(manifest)
 files={'tiny':tiny,'tuned':tuned,'pp090':p90,'pp085':p85}
 preds={k:validate_predictions(read(f),m,sha) for k,f in files.items()}
 plans=[]
 for label in ('tuned','pp090','pp085'):
  for mode in ('two_votes','union','anchor_veto'):
   plans.append((f'tiny-{label}-{mode}',[label,'tiny'],mode))
 for label in ('pp090','pp085'):
  for anchor in ('tuned',label):
   keys=[anchor]+[x for x in ('tuned',label,'tiny') if x!=anchor]
   plans.append((f'triple-{label}-{anchor}-anchor-veto',keys,'anchor_veto'))
  for mode in ('two_votes','union'):
   plans.append((f'triple-{label}-{mode}',['tuned',label,'tiny'],mode))
 outs=[]
 for name,keys,mode in plans:
  records=[]
  for k in idx:
   rs=[preds[key][k] for key in keys];vals=[r['value'] for r in rs];known=[v for v in vals if v is not None]
   # A disagreeing non-null vote is always a veto. Neither preprocessing views
   # nor two threshold choices on one model count as independent readers.
   if len(set(known))>1:value=None;reason='conflict_veto'
   elif not known:value=None;reason='all_abstained'
   elif mode=='two_votes' and len(known)>=2:value=known[0];reason='same_nonconflicting_two_or_more_readers'
   elif mode=='union':value=known[0];reason='one_or_more_nonconflicting_candidate'
   elif mode=='anchor_veto' and (vals[0] is not None or len(known)>=2):value=known[0];reason='anchor_no_conflict_or_two_others_agree'
   else:value=None;reason='not_enough_agreement'
   r={field:rs[0][field] for field in ['row_id','field','source_sha256','roi_rgb_sha256']};r.update(value=value,score=None,reason=reason,elapsed_ms=sum(q['elapsed_ms'] for q in rs) if all(q['elapsed_ms'] is not None for q in rs) else None);records.append(r)
  p={'schema':SCHEMA,'manifest_sha256':sha,'name':name,'artifacts':{files[key].name:digest(files[key]) for key in keys},'policy':'exploratory_dev_anchored','records':records};validate_predictions(p,m,sha);path=outdir/(name+'.json');dump(path,p);outs.append(path)
 # List exact disagreement row identities without truth, merged by scorer afterwards.
 conflicts=[]
 for k in idx:
  options={key:preds[key][k]['value'] for key in files}
  if len(set(v for v in options.values() if v is not None))>1:
   conflicts.append(dict(row_id=k,field=idx[k]['field'],options=options))
 dump(outdir/'conflicts.json',dict(scope='development post-hoc conflict table; no truth consumed',conflicts=conflicts))
 return outs
if __name__=='__main__':
 here=Path(__file__).resolve().parent;ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,default=here/'manifest.json');ap.add_argument('--tiny',type=Path,default=here/'sequence-tiny.json');ap.add_argument('--tuned',type=Path,default=here/'rerun-tuned.json');ap.add_argument('--pp090',type=Path,default=here/'ppocr-090.json');ap.add_argument('--pp085',type=Path,default=here/'ppocr-085.json');ap.add_argument('--outdir',type=Path,default=here/'routing-matrix')
 a=ap.parse_args();a.outdir.mkdir(exist_ok=True);generate(a.manifest,a.tiny,a.tuned,a.pp090,a.pp085,a.outdir)
