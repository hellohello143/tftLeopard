from pathlib import Path
import json,hashlib,sys,time
from PIL import Image
import numpy as np
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent;sys.path.insert(0,str(E/'thumbnail-ridges-fast'));from frame import run
def score(q,g):
    n=max(0,min(q[2],g[2])-max(q[0],g[0]))*max(0,min(q[3],g[3])-max(q[1],g[1]));return n/max(1,(q[2]-q[0])*(q[3]-q[1])+(g[2]-g[0])*(g[3]-g[1])-n)
def pair(a,b):
    if not a or not b:return []
    q=np.array([[score(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def go():
    f=P/'private/frozen-reference.json';d=json.loads(f.read_text());assert hashlib.sha256((E/'thumbnail-ridges-fast/fast_ridges.py').read_bytes()).hexdigest()==d['predictor_sha256'];src=E.parents[1]/d['file'];assert hashlib.sha256(src.read_bytes()).hexdigest()==d['sha256']
    with Image.open(src) as im:
        rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in d['refs'])
    refs=d['refs'];gt=[q['xyxy'] for q in refs];out={};mat={}
    for cap in [8,16]:
        ms=[];prev=None
        for j in range(8):
            t=time.perf_counter();r=run(src,'board_verified',cap);a=json.dumps(r,allow_nan=False);dt=(time.perf_counter()-t)*1000
            if j:assert prev==a;ms.append(dt)
            else:prev=a
        b=[v['bbox_xyxy_px'] for v in r['candidates']];mm=pair(b,gt);idx=next(i for i,q in enumerate(refs) if q['qualifier']=='drag_highlight_display');out[str(cap)]=dict(refs=len(gt),proposals=len(b),matches=len(mm),missed=len(gt)-len(mm),unmatched=len(b)-len(mm),independent_drag_display_matched=any(j==idx for i,j in mm),clear_refs=sum(q['qualifier']=='clear' for q in refs),clear_matches=len(pair(b,[q['xyxy'] for q in refs if q['qualifier']=='clear'])),local_bench_refs=sum(q['zone_hint']=='bench' for q in refs),bench_matches=len(pair(b,[q['xyxy'] for q in refs if q['zone_hint']=='bench'])),p50_ms=round(float(np.median(ms)),1),p95_ms=round(float(np.percentile(ms,95)),1),timed_calls=len(ms));mat[str(cap)]=mat.get(str(cap),b)
    # Now consult separately authorized frozen consensus solely for secondary marked dragged-display bounds.
    cp=src.parent/'PRIVATE-consensus-vakio-review.json';assert hashlib.sha256(cp.read_bytes()).hexdigest()=='26f954fe1fed60ad2833ebb3772ea978e099ddc84c871f2f7ba2cf41d7e5a630'
    # This file's structure is preserved in separate evaluator after independent primary result.
    return dict(scope='One newly acquired 640 source, 12 selected plausible visible body refs before predictor or semantic review. Cyan highlighted dragged display distinctly tagged; not deployed cell/rank/identity. Geometry-only 640 ridge source-bound CLI, one-to-one IoU≥.50, incomplete partial refs. No known occupancy or body ID.',results=out),mat
if __name__=='__main__':
 a,b=go();print(json.dumps(a,indent=2));(P/'private/predicted-boxes.json').write_text(json.dumps(b))
