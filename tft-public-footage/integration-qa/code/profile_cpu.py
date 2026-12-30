"""Warm CPU profiling on generated scenes only. No game-performance extrapolation."""
import argparse,statistics,time,platform
from pathlib import Path
from PIL import Image,ImageDraw
from contracts import *
from readers import EntityReader,PretrainedReader,RealReader,import_from
from unified_inference import make_demo
def stat(a):
 s=sorted(a);return dict(n=len(s),median_ms=statistics.median(s),p95_nearest_rank_ms=s[math.ceil(.95*len(s))-1],max_ms=s[-1])
def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',required=True,type=Path);p.add_argument('--private-model-manifest',type=Path);p.add_argument('--entity-weights-sha256',required=True);p.add_argument('--readers',nargs='+',choices=['pp-tiny','pp-medium','private-real'],default=['pp-tiny']);p.add_argument('--repeat',type=int,default=5);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
 require(2<=a.repeat<=20,'repeat 2–20')
 start=time.perf_counter_ns();entity=EntityReader(a.workspace,a.entity_weights_sha256);entity_load=(time.perf_counter_ns()-start)/1e6
 syn=import_from(a.workspace/'tft-vnext-train/entity-localization/v2','synthetic')
 frames=[Image.fromarray(syn.draw_scene(s,'challenge')[0]).convert('RGB') for s in (981015,981016,981017)]
 times=[];counts=[]
 warm=entity(frames[0])
 for _ in range(a.repeat):
  for frame in frames:
   t=time.perf_counter_ns();r=entity(frame);times.append((time.perf_counter_ns()-t)/1e6);counts.append(len(r))
 require(max(counts)>0,'generated scene did not exercise nonempty entity work path')
 im,profile,sha0=make_demo();crops=[(im.crop(r['roi_xyxy']),r['field']) for r in profile['fields']]
 result={'scope':'Synthetic generated 640-square frames/crops CPU; startup and warm stage timings. No decode, acquisition, video, quality, or throughput guarantee. Shared host may be contended.','python':platform.python_version(),'entity':dict(load_ms=entity_load,warm=stat(times),candidate_counts=counts,meta=entity.meta),'ocr':{}}
 for name in a.readers:
  require(name!='private-real' or a.private_model_manifest is not None,'explicit private model manifest required')
  t=time.perf_counter_ns();reader=RealReader(a.workspace,a.private_model_manifest) if name=='private-real' else PretrainedReader(a.workspace,name);load=(time.perf_counter_ns()-t)/1e6
  for crop,f in crops:reader(crop,f)
  times=[];frames_ms=[]
  for _ in range(a.repeat):
   z=time.perf_counter_ns()
   for crop,f in crops:
    t=time.perf_counter_ns();reader(crop,f);times.append((time.perf_counter_ns()-t)/1e6)
   frames_ms.append((time.perf_counter_ns()-z)/1e6)
  result['ocr'][name]=dict(load_ms=load,warm_per_crop=stat(times),warm_three_crop_frame=stat(frames_ms),meta=reader.meta)
 write(a.out,result)
if __name__=='__main__':main()
