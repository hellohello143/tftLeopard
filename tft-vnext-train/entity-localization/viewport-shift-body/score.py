import json,hashlib,sys,time
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'validated-viewport-ridges'));from viewport import run as validated
sys.path.insert(0,str(E/'native-scaled-ridges'));from highres_frame import run as preview
def iou(a,b):
 z=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return z/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-z)
def match(a,b):
 if not a or not b:return []
 q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def go():
 f=P/'private/frozen-reference.json';d=json.loads(f.read_text());assert all(hashlib.sha256((P/k).read_bytes()).hexdigest()==v for k,v in d['predictor_sha'].items());out={cap:dict(frames=0,refs=0,props=0,matches=0,clear_refs=0,clear_matches=0,bench_refs=0,bench_matches=0,ms=[]) for cap in [8,16]};n=0
 for i,row in enumerate(d['rows']):
    p=E.parents[1]/row['file'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
    with Image.open(p) as im:rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in row['refs'])
    vr=validated(raw,'board_verified',None);assert not vr['candidates'] and vr['reason']=='board_or_viewport_unverified';n+=1
    rr=row['refs'];gt=[v['xyxy'] for v in rr];clear=[v['xyxy'] for v in rr if v['qualifier']=='clear'];bench=[v['xyxy'] for v in rr if v['zone_hint']=='bench']
    for rep in range(4):
     for cap in [8,16][::1 if (i+rep)%2 else -1]:
        t=time.perf_counter()
        # Caller-supplied approximate preview-only full raster; NOT independently calibrated viewport.
        r=preview(p.read_bytes(),'board_verified','halfscale',cap);json.dumps(r,allow_nan=False);dt=(time.perf_counter()-t)*1000
        a=out[cap]
        if rep:a['ms'].append(dt);continue
        b=[v['bbox_xyxy_px'] for v in r['candidates']];a['frames']+=1;a['refs']+=len(gt);a['props']+=len(b);a['matches']+=len(match(b,gt));a['clear_refs']+=len(clear);a['clear_matches']+=len(match(b,clear));a['bench_refs']+=len(bench);a['bench_matches']+=len(match(b,bench))
 for a in out.values():
    ts=a.pop('ms');a.update(missed=a['refs']-a['matches'],unmatched=a['props']-a['matches'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1),warm_calls=len(ts))
 return dict(scope='Three new 1280 source previews, two creators; actual viewport independently uncertain (shift/decorations/avatar/inset). Three valid viewport strict abstentions, then OPTIONAL full preview-raster geometry-only diagnostic, no calibrated native mapping or game cell. Body refs and crop hashes frozen before prediction, partial/clear/bench subgroups. Full read→SHA→decode→halfscale geometry→JSON timing, no OCR/state. Not position/occupancy/identity accuracy.',verified_viewport_abstentions=n,preview_only_diagnostic=out)
if __name__=='__main__':print(json.dumps(go(),indent=2))
