"""Frozen screening: material check before running expensive full parity."""
import sys,json,time,cProfile,pstats,statistics
from pathlib import Path
import numpy as np
from PIL import Image
from item_shapes_sat import sat_inplace
from proposals import _sat
from item_shapes_channels import directional_max,item_shapes_channels
P=Path(__file__).resolve().parent;E=P.parent;S=E.parent/'modern-global-acquisition'
sys.path.insert(0,str(E/'item-shapes-stride-transfer'))
from transfer_benchmark import cohort
def run():
    reps={}
    for r in cohort():reps.setdefault(tuple(r['size']),S/'private'/r['file'])
    pr=cProfile.Profile();pr.enable()
    for path in reps.values():
      with Image.open(path) as im:item_shapes_channels(im,64)
    pr.disable();st=pstats.Stats(pr)
    sat=next(v[3] for (fn,l,n),v in st.stats.items() if n=='_sat')
    q={'prior':[],'inplace':[]};planes=0
    for path in reps.values():
      with Image.open(path) as im:
        rgb=np.asarray(im.convert('RGB').resize((704,396),Image.Resampling.BILINEAR),dtype=np.float32)
      a=(directional_max(rgb,1),directional_max(rgb,0),rgb@np.array([.299,.587,.114],np.float32))
      reference=tuple(_sat(z).tobytes() for z in a)
      assert reference==tuple(sat_inplace(z).tobytes() for z in a);planes+=3
      for j in range(10):
        for name in ('prior','inplace') if j%2==0 else ('inplace','prior'):
          fn=_sat if name=='prior' else sat_inplace
          w=time.perf_counter();c=time.process_time();out=[fn(z) for z in a];dt=(time.process_time()-c)*1000;wall=(time.perf_counter()-w)*1000
          q[name].append((dt,wall));assert tuple(z.tobytes() for z in out)==reference
    def stats(v):
      a=np.asarray(v);return dict(calls=len(a),cpu_total_ms=round(float(a[:,0].sum()),3),cpu_p50_ms=round(float(np.median(a[:,0])),3),cpu_p95_ms=round(float(np.percentile(a[:,0],95)),3),wall_p50_ms=round(float(np.median(a[:,1])),3))
    x=stats(q['prior']);y=stats(q['inplace']);gain=1-y['cpu_total_ms']/x['cpu_total_ms']
    return dict(scope='fixed three source-representative CPU screen; each timed call three SAT planes; no source output, safety check before full benchmark',profile_total_ms=round(st.total_tt*1000,3),profile_sat_cumulative_ms=round(sat*1000,3),profile_sat_fraction=round(sat/st.total_tt,4),planes_exact=planes,prior=x,inplace=y,relative_cpu_gain=round(gain,4),continue_to_full=bool(gain>=.10 and sat/st.total_tt>=.15),qualification=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
