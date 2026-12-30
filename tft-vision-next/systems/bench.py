"""Offline timing only on the versioned synthetic fixture (no video/network input)."""
import argparse, hashlib, json, math, os, platform, statistics, subprocess, sys, tempfile, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(); ap.add_argument('--project',type=Path,default=HERE.parent.parent/'tft-intelligence'); ap.add_argument('--repeat',type=int,default=5); ap.add_argument('--out',type=Path); args=ap.parse_args()
if not 2<=args.repeat<=100:ap.error('--repeat between 2 and 100')
p=args.project/'workstreams/vision'; f=p/'fixture'
sys.path.insert(0,str(p)); from pipeline import run; from vision import samples,sha
def version(cmd):
 return subprocess.run(cmd,capture_output=True,text=True,check=True).stdout.splitlines()[0]
def spans(seq):
 seq=sorted(seq);return {'median':statistics.median(seq),'max':max(seq),'min':min(seq),'n':len(seq),'p95_nearest_rank':seq[math.ceil(.95*len(seq))-1]}
results={}
# No image evidence or source content persisted. Cleanup on errors, keep report only.
with tempfile.TemporaryDirectory(dir=HERE) as tmp:
 t=Path(tmp); db=t/'policy.sqlite'; subprocess.run([sys.executable,str(p.parent/'acquisition/ingest.py'),'--db',str(db),'register','--media',str(f/'fixture.mkv'),'--grant',str(f/'grant.json'),'--evidence',str(f/'permission.txt')],check=True,capture_output=True)
 for mode in ['decode_ppm','grant_gated_end_to_end']:
  secs=[]
  for i in range(1+args.repeat):
   start=time.perf_counter()
   if mode=='decode_ppm': count=sum(1 for _ in samples(f/'fixture.mkv',.04))
   else:
    v=run(f/'fixture.mkv',db,'vision-fixture-grant-1',f/'calibration.json',f/'mapping.json',t/f'r{i}',.04,True);count=v['decoded_samples'];assert v['counts']['facts']==15
   elapsed=time.perf_counter()-start;assert count==7;secs.append(elapsed)
  results[mode]={'first_run_seconds':secs[0],'repeat_seconds':secs[1:],'repeat_summary_seconds':spans(secs[1:]),'samples_per_run':7}
d={'schema':'systems-microbench-v1','synthetic_only':True,'fixture_sha256':sha(f/'fixture.mkv'),'code_sha256':{name:sha(p/name) for name in ['pipeline.py','vision.py','normalize.py']},'python':sys.version.split()[0],'platform':platform.system()+' '+platform.machine(),'ffmpeg':version(['ffmpeg','-version']),'tesseract':version(['tesseract','--version']),'environment':{k:os.environ.get(k) for k in ['OMP_THREAD_LIMIT','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS']},'results':results,'notes':'Low-n smoke timing; first run not cold-cache; warm process, spawned ffmpeg/ocr; no hardware/production throughput inference.'}
s=json.dumps(d,indent=2);print(s) if not args.out else args.out.write_text(s+'\n')
