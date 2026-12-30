"""Provenance-check archived OCR results; preserve manual visibility gating and alternate ROI."""
from common import *
from score import refs
from PIL import Image
import argparse
def translate(manifest,files,out,name,private,stage=None,alternate_manifest=None,truth=None):
 m=read(manifest);idx=validate_manifest(m);pairs={(r['source_sha256'],r['field']):r for r in idx.values()}
 ref=refs(m,read(truth or manifest.with_name('truth.json')),digest(manifest))
 records=[]; provenance={f.name:digest(f) for f in files}
 if stage:
  s=read(stage);provenance[stage.name]=digest(stage)
  st={r['sha256']:r for r in s['records']}
  require(len(st)==12,'stage report source count')
 for f in files:
  d=read(f)
  for r in d['records']:
   old=pairs[(r['source_sha256'],r['field'])]
   gold=ref[old['row_id']]
   require(r['manual_ground_truth']==gold,'legacy truth mismatch')
   if gold is not None:require('normalized_candidate' in r,'missing visible legacy result')
   else:require(r.get('normalized_candidate') is None and r.get('candidate') is None,'legacy gate contradiction')
   roi=r.get('roi_rgb_sha256');box=r['roi_xyxy'];v=r.get('normalized_candidate');reason=r.get('reason');score=r.get('score')
   if stage and r['field']=='phase.round_raw':
    x=st[r['source_sha256']];require(x['manually_read']==r['manual_ground_truth'],'stage truth mismatch')
    box=x['roi_xyxy'];require(box==old['roi_xyxy'],'stage ROI mismatch')
    roi=None;v=x['predicted'];score=None;reason='archived_stage_consensus' if v is not None else 'archived_stage_abstained'
   if box!=old['roi_xyxy']:
    if alternate_manifest is None:raise ValueError('legacy crop differs; require alternate manifest')
    b=old['roi_xyxy'];require(b[0]<=box[0]<box[2]<=b[2] and b[1]<=box[1]<box[3]<=b[3],'alternate ROI outside canonical')
    fp=private/old['local_name'];require(digest(fp)==old['source_sha256'],'source hash mismatch')
    with Image.open(fp) as im:newroi=pixel_digest(im.convert('RGB').crop(box))
    require(roi==newroi,'alternate ROI hash mismatch')
    old.update(roi_xyxy=box,roi_rgb_sha256=newroi,row_id=rid(old['source_sha256'],old['field'],box,newroi))
   elif roi is not None:require(roi==old['roi_rgb_sha256'],'legacy ROI hash mismatch')
   if v is None and not reason:reason='legacy_abstained_unspecified'
   rec={k:old[k] for k in ('row_id','field','source_sha256','roi_rgb_sha256')};rec.update(value=v,score=score,reason=reason,elapsed_ms=None)
   records.append(rec)
 if alternate_manifest:
  validate_manifest(m);dump(alternate_manifest,m)
 manifest=alternate_manifest or manifest
 p={'schema':SCHEMA,'manifest_sha256':digest(manifest),'name':name,'artifacts':provenance,'policy':'legacy_manual_visibility_gate','records':records}
 validate_predictions(p,m,digest(manifest));dump(out,p)
if __name__=='__main__':
 here=Path(__file__).resolve().parent;ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,default=here/'manifest.json');ap.add_argument('--private',type=Path,default=here.parents[1]/'tft-cloud-test/private');ap.add_argument('--name',required=True);ap.add_argument('--out',required=True,type=Path);ap.add_argument('--stage',type=Path);ap.add_argument('--alternate-manifest',type=Path);ap.add_argument('files',nargs='+',type=Path)
 a=ap.parse_args();translate(a.manifest,a.files,a.out,a.name,a.private,a.stage,a.alternate_manifest)
