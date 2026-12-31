"""Frozen prospective partial geometry review, current arena skin variety."""
import json,hashlib,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'thumbnail-ridges-fast'));from frame import run
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iou(a,b):
 z=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return z/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-z)
def match(a,b):
 if not a or not b:return []
 q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def go():
 protocol=P/'private/protocol.json';f=json.loads((P/'private/frozen-reference.json').read_text());assert sha(protocol)==f['protocol_sha256'];assert all(sha(P/k)==v for k,v in json.loads(protocol.read_text())['code_sha256'].items())
 agg={cap:dict(frames=0,refs=0,matches=0,props=0,clear_refs=0,clear_matches=0,bench_refs=0,bench_matches=0,ms=[],frame_matches=[]) for cap in [8,16]}
 for i,row in enumerate(f['rows']):
    p=E.parent/row['file'];assert sha(p)==row['sha256'];refs=row['refs']
    with Image.open(p) as im:
        rgb=im.convert('RGB');assert rgb.size==(640,360) and all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in refs)
    gt=[v['xyxy'] for v in refs];clear=[v['xyxy'] for v in refs if v['qualifier']=='clear'];bench=[v['xyxy'] for v in refs if v['zone_hint']=='bench'];base={}
    for rep in range(4):
      for cap in [8,16][::1 if (i+rep)%2 else -1]:
        t=time.perf_counter();r=run(p,'board_verified',cap);enc=json.dumps(r,allow_nan=False);dt=(time.perf_counter()-t)*1000
        a=agg[cap]
        if rep:
            assert base[cap]==enc;a['ms'].append(dt);continue
        base[cap]=enc;b=[v['bbox_xyxy_px'] for v in r['candidates']];m=len(match(b,gt));a['frames']+=1;a['refs']+=len(gt);a['props']+=len(b);a['matches']+=m;a['clear_refs']+=len(clear);a['clear_matches']+=len(match(b,clear));a['bench_refs']+=len(bench);a['bench_matches']+=len(match(b,bench));a['frame_matches'].append(m)
 for a in agg.values():
    ts=a.pop('ms');a.update(missed=a['refs']-a['matches'],unmatched=a['props']-a['matches'],frames_with_match=sum(v>0 for v in a.pop('frame_matches')),p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1),warm_calls=len(ts))
 return dict(scope='Five actual current 640 source VOD preview stills with diverse arena skins, three previously unseen creator groups and two known creators different VODs. Unchanged fixed cap8/16; partial selected plausible visible actor boxes, not exhaustive inventory. Clear and local bench subset scores rematched independently, not disjoint. No calibrated cells, occupancy, deployment, identity or capture timestamp. Three warmed repeats each source/cap; full file→hash→decode→geometry→JSON. Unmatched may include unreviewed actors; not measured false positives.',aggregate=agg)
if __name__=='__main__':print(json.dumps(go(),indent=2))
