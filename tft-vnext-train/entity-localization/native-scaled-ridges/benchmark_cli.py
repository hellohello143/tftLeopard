"""Complete file read to JSON serialization on both previously scored six-source cohorts."""
import json,time,sys,hashlib
from pathlib import Path
import numpy as np
from highres_frame import run,P
def go():
    arms=['halfscale','native_scale'];ts={k:[] for k in arms};seen=set();count={k:0 for k in arms}
    manifests=[P/'native1280-transfer/private/frozen-reference.json',Path(__file__).resolve().parent/'private/frozen-reference.json']
    for fp in manifests:
      for row in json.loads(fp.read_text())['rows']:
        f=P.parents[1]/row['file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==row['sha256'] and row['sha256'] not in seen;seen.add(row['sha256']);first={}
        for rep in range(5):
          for arm in arms[::1 if (rep+len(seen))%2 else -1]:
            t=time.perf_counter();out=run(f.read_bytes(),'board_verified',arm,8);data=json.dumps(out,allow_nan=False);dt=(time.perf_counter()-t)*1000
            assert out['state_write'] is False and all(r['occupancy']=='unknown' and r['unit_id'] is None and r['cell'] is None for r in out['candidates'])
            if rep:assert first[arm]==data;ts[arm].append(dt)
            else:first[arm]=data;count[arm]+=len(out['candidates'])
    return dict(scope='Complete local file read -> SHA -> decode -> body geometry -> source-coordinate candidate JSON serialization across the 12 prior reviewed 1280 stills. Paired interleaved calls, 4 postwarm each arm/frame, not OCR/identity/cell accuracy or qualified FPS. Full emitted records deterministic per source; no private rows exported.',frames=len(seen),arms={k:dict(candidates=count[k],timed_calls=len(ts[k]),p50_ms=round(float(np.median(ts[k])),2),p95_ms=round(float(np.percentile(ts[k],95)),2)) for k in arms})
if __name__=='__main__':print(json.dumps(go(),indent=2))
