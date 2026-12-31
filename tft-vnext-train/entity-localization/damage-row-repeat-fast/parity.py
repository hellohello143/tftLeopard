import hashlib,json,time,sys
from pathlib import Path
import numpy as np
from PIL import Image
from fast_repeat import locate as fast
P=Path(__file__).resolve().parent;E=P.parent;sys.path.insert(0,str(E/'damage-row-repeat'));from repeat_rows import locate as old
def go():
    f=json.loads((P/'private/freeze.json').read_text());assert all(hashlib.sha256((P/k).read_bytes()).hexdigest()==v for k,v in f['code_sha256'].items())
    rows=[]
    for m in [E/'damage-viewport/private/old-dev-reference.json',E/'damage-row-repeat/private/negative-controls.json',E/'damage-pane-gate/private/extra-negative-review.json']:rows+=json.loads(m.read_text())['rows']
    seen=set();cnt=0;times=[[],[]]
    for i,q in enumerate(rows):
        p=E.parents[1]/q['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==q['sha256'] and q['sha256'] not in seen;seen.add(q['sha256'])
        aa=[]
        for j in range(3):
            for k in ([0,1] if (i+j)%2 else [1,0]):
                t=time.perf_counter()
                with Image.open(p) as im:r=(old,fast)[k](im,scene='damage_panel_visible',viewport=[0,0,*im.size])
                dt=(time.perf_counter()-t)*1000
                if j:times[k].append(dt)
                else:aa.append((k,r))
        a,b=sorted(aa);assert a[1]==b[1],q['sha256'];cnt+=len(a[1])
    return dict(scope='Exact complete candidate output dictionary parity for both frozen row algorithms on 68 old positive/negative sources, forced visible scene for both to exercise computation. No new semantic truth or actual 2560 holdout used. Interleaved paired decode+row geometry 2 postwarm calls per arm/frame. This is runtime-only, not new semantic accuracy.',frames=len(seen),complete_candidate_records_equal=cnt,arms={k:dict(timed_calls=len(v),p50_ms=round(float(np.median(v)),2),p95_ms=round(float(np.percentile(v,95)),2)) for k,v in zip(['original','cached'],times)})
if __name__=='__main__':print(json.dumps(go(),indent=2))
