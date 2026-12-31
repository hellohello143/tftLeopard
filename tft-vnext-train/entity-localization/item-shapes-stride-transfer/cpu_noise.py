"""Fixed paired CPU/wall and baseline self-noise replication, aggregate only."""
from pathlib import Path
import time,json,math,collections
import numpy as np
from transfer_benchmark import cohort,call,serial
P=Path(__file__).resolve().parent;S=P.parent.parent/'modern-global-acquisition'
def cg():
    out={}
    for f in ('/sys/fs/cgroup/cpu.stat','/sys/fs/cgroup/cpu.pressure'):
      try:
        for line in Path(f).read_text().splitlines():
          v=line.split()
          if f.endswith('cpu.stat') and len(v)==2 and v[1].isdigit():out['cpu.stat.'+v[0]]=int(v[1])
          elif f.endswith('cpu.pressure') and v and v[0] in ('some','full'):
            for x in v[1:]:
              if x.startswith('total='):out['pressure.'+v[0]+'.total_usec']=int(x.split('=',1)[1])
      except (OSError,ValueError):pass
    return out
def timed(path,arm):
    w=time.perf_counter();c=time.process_time();z=call(path,arm);cpu=(time.process_time()-c)*1000;wall=(time.perf_counter()-w)*1000
    return (cpu,wall),serial(z)
def stats(q):
    a=np.asarray(q);return dict(calls=len(a),cpu_p50_ms=round(float(np.median(a[:,0])),3),cpu_p95_ms=round(float(np.percentile(a[:,0],95)),3),cpu_total_s=round(float(a[:,0].sum()/1000),3),wall_p50_ms=round(float(np.median(a[:,1])),3),wall_p95_ms=round(float(np.percentile(a[:,1],95)),3))
def delta(a,b):
    ar=np.asarray(a);br=np.asarray(b);d=ar-br
    return dict(pairs=len(d),cpu_stride_faster=int((d[:,0]>0).sum()),wall_stride_faster=int((d[:,1]>0).sum()),median_cpu_delta_baseline_minus_stride_ms=round(float(np.median(d[:,0])),3),median_wall_delta_baseline_minus_stride_ms=round(float(np.median(d[:,1])),3))
def run():
    rows=cohort();before=cg();baseline=[];stride=[];aa=[];bb=[]
    for i,r in enumerate(rows):
      path=S/'private'/r['file'];values={};ss=[]
      order=('A1','A2','A','B') if i%2==0 else ('B','A','A1','A2')
      for label in order:
        values[label],s=timed(path,'stride' if label=='B' else 'baseline');ss.append(s)
      assert len(set(ss))==1
      baseline.append(values['A']);stride.append(values['B']);aa.append(values['A1']);bb.append(values['A2'])
    after=cg();an=np.asarray(aa)-np.asarray(bb)
    return dict(scope='45 same fixed current-set developer rasters, no simultaneous benchmarking in lane; shared CPU wall tails; fixed one AB/BA pair and baseline A/A per frame, exact payload equality',baseline=stats(baseline),stride=stats(stride),paired=delta(baseline,stride),AA_noise=dict(pairs=len(an),median_abs_cpu_ms=round(float(np.median(np.abs(an[:,0]))),3),median_abs_wall_ms=round(float(np.median(np.abs(an[:,1]))),3),p95_abs_wall_ms=round(float(np.percentile(np.abs(an[:,1]),95)),3),signed_wall_median_A1_minus_A2=round(float(np.median(an[:,1])),3)),five_source_blocks=[delta(baseline[i:i+5],stride[i:i+5]) for i in range(0,45,5)],cgroup_delta={k:after[k]-before[k] for k in sorted(set(before)&set(after))},cgroup_scope='shared cgroup aggregate if readable; cannot attribute pressure to this lane alone',qualified=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
