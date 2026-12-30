import hashlib,json,time,sys
from pathlib import Path
from PIL import Image
import numpy as np
import fast_ridges
P=Path(__file__).resolve().parent;E=P.parent;sys.path.insert(0,str(E/'thumbnail-ridges'));from ridges import locate as prior
def run():
    fs=[E/'ridge-verifier/private/frozen-reference.json',E/'thumbnail-ridges/private/frozen-reference.json',E/'sparse-rail-cascade/private/frozen-reference.json',E/'lowres-board-scale/private/frozen-reference.json'];seen=set();elapsed=[[],[]];totals={};tested=0
    for f in fs:
        for r in json.loads(f.read_text())['rows']:
            p=E.parents[1]/r['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'] and r['sha256'] not in seen;seen.add(r['sha256'])
            if not r.get('board',True):continue
            tested+=1
            with Image.open(p) as im:
                for cap in [1,4,8,16,32]:
                    aa,bb=prior(im,cap),fast_ridges.locate(im,cap)
                    assert aa==bb,(r['sha256'],cap,aa[:1],bb[:1])
                    totals[cap]=totals.get(cap,0)+len(aa)
            for j in range(6):
                for u in ([0,1] if (tested+j)%2 else [1,0]):
                    t=time.perf_counter()
                    with Image.open(p) as im:result=(prior,fast_ridges.locate)[u](im,8)
                    ms=(time.perf_counter()-t)*1000
                    if j>0:elapsed[u].append(ms)
    stats=[dict(samples=len(t),p50_ms=round(float(np.median(t)),2),p95_ms=round(float(np.percentile(t,95)),2)) for t in elapsed]
    return dict(scope='Paired interleaved wall-clock CPU with same original private thumbs, PIL decode, image processing and full candidate lists. Includes 5 postwarm timing calls per arm per frame at cap 8. For all tested caps complete retained output geometry/ranks/float-rounded score/metadata compared for equality; one carousel outside board timing. No identity head, no proof of bit-equivalence on all possible inputs. No source bytes included.',distinct_benchmark_boards=tested,requested_rows=len(seen),equal_output_records_by_cap=totals,prior=stats[0],windowed=stats[1])
if __name__=='__main__':print(json.dumps(run(),indent=2))
