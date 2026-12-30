"""Run a frozen local predictor over every historical ROI, including hidden ones.
The function receives only RGB crop and field; not identifiers, labels, visibility or neighboring frames.
This is a behavioral protocol, NOT sandbox isolation of arbitrary imported Python.
"""
import argparse,importlib.util,sys,time,os,random
from pathlib import Path
from PIL import Image
from common import *
def load_module(path):
 path=Path(path).resolve();sys.path.insert(0,str(path.parent));spec=importlib.util.spec_from_file_location('diagnostic_predictor',path)
 if spec is None or spec.loader is None:raise ValueError('bad module path')
 mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
 return mod
def predict(manifest,private,module,out,name,artifacts,init=None,policy="blind_roi_only"):
 m=read(manifest);rows=validate_manifest(m); msha=digest(manifest)
 # Include explicit code/weights/config inputs; hash before and after. No hidden artifact download.
 files=[module,*artifacts];
 if len({p.name for p in files})!=len(files):raise ValueError('artifact basename collision')
 hashes={str(p):digest(p) for p in files}
 mod=load_module(module);pred=getattr(mod,'predict_crop')
 if init:getattr(mod,init)()
 # Deterministic shuffled order prevents temporal inference from file order.
 ordered=list(rows.values());random.Random(98213).shuffle(ordered)
 result=[]
 for r in ordered:
  source=private/r['local_name']
  if digest(source)!=r['source_sha256']:raise ValueError('source digest mismatch')
  with Image.open(source) as im:
   if im.size!=(640,640):raise ValueError('source size mismatch')
   crop=im.convert('RGB').crop(r['roi_xyxy'])
  if pixel_digest(crop)!=r['roi_rgb_sha256']:raise ValueError('ROI mismatch')
  start=time.perf_counter_ns();a=pred(crop,r['field']);ms=(time.perf_counter_ns()-start)/1e6
  if not isinstance(a,dict) or not {'value','score','reason'}<=set(a):raise ValueError('contract: return value, score, reason')
  row={k:r[k] for k in ('row_id','field','source_sha256','roi_rgb_sha256')};row.update(value=a['value'],score=a['score'],reason=a['reason'],elapsed_ms=ms)
  trace={k:a[k] for k in ('score_type','synthetic_threshold','roi_sha256_pixels_rgb','tight_roi_sha256_pixels_rgb','tight_roi_relative_xyxy') if k in a}
  if trace:
   if 'roi_sha256_pixels_rgb' in trace and trace['roi_sha256_pixels_rgb']!=hashlib.sha256(crop.tobytes()).hexdigest():raise ValueError('raw pixel trace mismatch')
   if 'tight_roi_relative_xyxy' in trace:
    b=trace['tight_roi_relative_xyxy']
    if len(b)!=4 or not (0<=b[0]<b[2]<=crop.width and 0<=b[1]<b[3]<=crop.height):raise ValueError('nested ROI exceeds source crop')
    if trace.get('tight_roi_sha256_pixels_rgb')!=hashlib.sha256(crop.crop(b).tobytes()).hexdigest():raise ValueError('nested ROI trace mismatch')
   row['trace']=trace
  result.append(row)
 if any(digest(p)!=hashes[str(p)] for p in files):raise ValueError('model artifacts changed during prediction')
 p={'schema':SCHEMA,'manifest_sha256':msha,'name':name,'artifacts':{Path(k).name:v for k,v in hashes.items()},'policy':policy,'records':result}
 validate_predictions(p,m,msha);dump(out,p)
if __name__=='__main__':
 here=Path(__file__).resolve().parent;ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--manifest',type=Path,default=here/'manifest.json');ap.add_argument('--private',type=Path,default=here.parents[1]/'tft-cloud-test/private')
 ap.add_argument('--module',type=Path,required=True);ap.add_argument('--artifact',action='append',type=Path,default=[]);ap.add_argument('--name',required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--init');ap.add_argument('--policy',choices=['blind_roi_only','exploratory_dev_anchored'],default='blind_roi_only')
 a=ap.parse_args()
 predict(a.manifest,a.private,a.module,a.out,a.name,a.artifact,a.init,a.policy)
