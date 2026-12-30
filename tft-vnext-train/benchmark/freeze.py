"""Freeze input crop identities and separate references from archival diagnostic reports."""
from pathlib import Path
from PIL import Image
import argparse
from common import *
def freeze(arch,out):
 source_meta=[]
 for f in ('diagnostic_sources.json','unused_sources.json'):
  source_meta+=read(arch/f)
 by_sha={r['image_sha256_from_lfs']:r for r in source_meta}
 rows=[]; labels=[]; frozen={}
 for name,cohort in [('ocr-results','original_dev'),('unused-baseline-results','formerly_unused')]:
  p=arch/(name+'.json'); frozen[p.name]=digest(p)
  for r in read(p)['records']:
   sha=r['source_sha256'];s=by_sha[sha]
   require(r['source_id']==s['image_id'],'source identity mismatch')
   fp=arch/'private'/s['local_name']; require(digest(fp)==sha,'source hash mismatch')
   with Image.open(fp) as im:
    require(im.size==(640,640),'source size mismatch');crop=im.convert('RGB').crop(r['roi_xyxy'])
   roi=pixel_digest(crop)
   if r.get('roi_rgb_sha256') is not None:require(r['roi_rgb_sha256']==roi,'archived ROI digest mismatch')
   k=rid(sha,r['field'],r['roi_xyxy'],roi)
   rows.append(dict(row_id=k,source_sha256=sha,local_name=s['local_name'],field=r['field'],roi_xyxy=r['roi_xyxy'],roi_rgb_sha256=roi,cohort=cohort))
   v=r['manual_ground_truth'];validate_value(r['field'],v);labels.append(dict(row_id=k,expected=v,visibility='hidden' if v is None else 'visible'))
 # Check independently archived unused GT before evaluation.
 u=read(arch/'unused_ground_truth.json')
 check={(r['source_sha256'],r['field']):(r['manual_ground_truth'],r['roi_xyxy']) for r in u}
 require(len(check)==18,'unused reference count')
 for r,label in zip(rows,labels):
  if r['cohort']=='formerly_unused':require(check[(r['source_sha256'],r['field'])]==(label['expected'],r['roi_xyxy']),'unused reference mismatch')
 require(sum(r['expected'] is not None for r in labels)==32,'visible reference denominator')
 manifest={'schema':SCHEMA,'purpose':'private development diagnostic; no train/release','rows':rows};validate_manifest(manifest)
 dump(out/'manifest.json',manifest)
 dump(out/'truth.json',{'schema':SCHEMA,'manifest_sha256':digest(out/'manifest.json'),'source_reports_sha256':frozen,'labels':labels})
 print(f'{len(rows)} crop checks, 32 visible / 4 hidden; preserved original boxes and hashes')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--archive',type=Path,default=Path(__file__).resolve().parents[2]/'tft-cloud-test');ap.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=ap.parse_args();freeze(a.archive,a.out)
