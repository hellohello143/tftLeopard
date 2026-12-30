"""Generated-only cache benchmark. Hits are exact repeated pixels, not new-frame throughput."""
import argparse,time,statistics,math,json
from pathlib import Path
from runtime_dispatch import FrozenEntityRunner,sha_bytes,V2
from synthetic import draw_scene
def summary(v):
 x=sorted(v);return dict(n=len(x),p50_ms=statistics.median(x),p95_nearest_rank_ms=x[math.ceil(.95*len(x))-1],max_ms=x[-1])
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--repeat',type=int,default=10);a=p.parse_args()
 assert 2<=a.repeat<=30
 wp=V2/'weights.npz';h=sha_bytes(wp.read_bytes());enabled=FrozenEntityRunner(wp,h,max_entries=8);disabled=FrozenEntityRunner(wp,h,max_entries=0)
 rgb=[draw_scene(seed,'challenge')[0] for seed in (891015,891016,891017)]
 scope=dict(source_sha256='a'*64,profile_sha256='b'*64,source_class='generated_fixture')
 cold=[];hits=[];full=[]
 for k,img in enumerate(rgb):
  t=time.perf_counter_ns();p=enabled.observe(img,**scope);cold.append((time.perf_counter_ns()-t)/1e6)
  q=disabled.observe(img,**scope);assert p['candidates']==q['candidates']
 for n in range(a.repeat):
  for k,img in enumerate(rgb):
   kwargs={**scope,'source_pts':{'pts':n*3+k,'timebase':'1/30'}}
   t=time.perf_counter_ns();p=enabled.observe(img,**kwargs);hits.append((time.perf_counter_ns()-t)/1e6)
   t=time.perf_counter_ns();q=disabled.observe(img,**kwargs);full.append((time.perf_counter_ns()-t)/1e6)
   assert p['cache_status']=='exact_scoped_cache_hit' and p['candidates']==q['candidates'] and p['source_pts']==q['source_pts']
 d=dict(scope='Generated-only 3 previously computed repeated pixel-identical frames; no new-frame cache-hit throughput claim; includes frame hash and JSON copy. No disk/raw pixels retained.',uncached=summary(full),first_cache_misses=summary(cold),exact_hits=summary(hits),cache=enabled.metrics(),disabled_cache=disabled.metrics(),all_candidates_and_pts_parity=True)
 a.out.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))
if __name__=='__main__':main()
