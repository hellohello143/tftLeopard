"""Repeated warm CPU crop-only latency, no truth loaded and no pixel outputs."""
from pathlib import Path
from PIL import Image
import argparse,math,statistics,time,random,sys
from common import *
from predict import load_module
def spans(values):
 s=sorted(values);return dict(n=len(s),median=statistics.median(s),p95_nearest_rank=s[math.ceil(len(s)*.95)-1],minimum=s[0],maximum=s[-1])
def main():
 ap=argparse.ArgumentParser();here=Path(__file__).resolve().parent
 ap.add_argument('--manifest',type=Path,default=here/'manifest.json');ap.add_argument('--private',type=Path,default=here.parents[1]/'tft-cloud-test/private');ap.add_argument('--module',type=Path,required=True);ap.add_argument('--artifact',type=Path,action='append',default=[]);ap.add_argument('--repeat',type=int,default=5);ap.add_argument('--out',type=Path,required=True)
 a=ap.parse_args()
 if not 2<=a.repeat<=20:ap.error('2–20 repeats')
 rows=validate_manifest(read(a.manifest));pre=[]
 for r in rows.values():
  p=a.private/r['local_name'];require(digest(p)==r['source_sha256'],'source hash')
  with Image.open(p) as im:crop=im.convert('RGB').crop(r['roi_xyxy'])
  require(pixel_digest(crop)==r['roi_rgb_sha256'],'pixel hash')
  pre.append((r['row_id'],crop,r['field']))
 files=[a.module,*a.artifact];before={p:digest(p) for p in files}
 start=time.perf_counter_ns();module=load_module(a.module);import_ms=(time.perf_counter_ns()-start)/1e6
 run_times=[];per_calls=[];canonical={}
 for i in range(a.repeat+1):
  order=list(pre);random.Random(43+i).shuffle(order);ms=[];state={};start=time.perf_counter_ns()
  for k,c,f in order:
   t=time.perf_counter_ns();res=module.predict_crop(c.copy(),f);ms.append((time.perf_counter_ns()-t)/1e6)
   validate_value(f,res['value']);validate_score(res['score']);state[k]=(res['value'],res['reason'])
  total=(time.perf_counter_ns()-start)/1e6
  if i==0:canonical=state;warmup_ms=total
  else:
   require(state==canonical,'candidate changed across order/repeat; no deterministic consistency')
   per_calls+=ms;run_times.append(total)
 require(before=={p:digest(p) for p in files},'artifacts changed')
 dump(a.out,dict(scope='in-memory CPU reviewed crops only; not isolated timing, video throughput or model accuracy',manifest_sha256=digest(a.manifest),artifacts={p.name:v for p,v in before.items()},import_ms=import_ms,first_pass_ms=warmup_ms,fields_per_pass=len(pre),warm_passes_ms=run_times,warm_pass_summary_ms=spans(run_times),warm_calls_summary_ms=spans(per_calls),same_candidates_each_pass=True,source_pixels_exported=False))
if __name__=='__main__':main()
